"""Delegate image generation and independent reviews to another agent CLI.

Models, effort and the generated-art folder come from game-dev.json (`models`, `paths`);
nothing is pinned here. Image generation always runs in Codex. A review runs in the agent
that is NOT running this script (Codex reviews a Claude session, Claude reviews a Codex
session), so a change is never accepted by the context that made it.

    python3 tools/game-dev/delegate.py check
    python3 tools/game-dev/delegate.py image --out assets/generated/hero.png --prompt p.md [--ref concept.png]
    python3 tools/game-dev/delegate.py review code --brief brief.md [--attach diff.patch] [--reviewer auto|codex|claude]
    python3 tools/game-dev/delegate.py review visual --brief brief.md --attach shot.png [--attach concept.png]

Add --dry-run to print the command instead of running it. Exit codes: 0 ok, 2 delegation error.
"""

import argparse
import datetime
import hashlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gamedev_config  # noqa: E402

PROMPTS = Path(__file__).resolve().parent / "prompts"
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp", ".gif"}
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
# Plugins and apps bring their own MCP servers, which a config override cannot switch off;
# notify starts an external program after each turn. Since 0.176 `codex exec` asks for approvals like
# the TUI: a user's automatic approval reviewer could then let a command out of the sandbox, and
# without one Codex rejects the request. "never" keeps every command inside.
CODEX_LOCKDOWN = ("--disable", "plugins", "--disable", "apps", "--disable", "computer_use",
                  "--disable", "browser_use", "-c", "notify=[]", "-c", 'approval_policy="never"')
# Per-session identifiers, and the effort variable that would override --effort. Provider configuration
# (CODEX_HOME, CLAUDE_CONFIG_DIR, ...) must reach the child.
SESSION_MARKERS = {
    "AI_AGENT", "CLAUDECODE", "CLAUDE_PID", "CLAUDE_CODE_ENTRYPOINT", "CLAUDE_CODE_SESSION_ID",
    "CLAUDE_CODE_HOST_SESSION_ID", "CLAUDE_CODE_CHILD_SESSION", "CLAUDE_CODE_SESSION_ATTENDED",
    "CLAUDE_CODE_MESSAGING_SOCKET", "CLAUDE_CODE_MESSAGING_TOKEN", "CODEX_THREAD_ID", "CODEX_SESSION_ID",
    "CLAUDE_CODE_EFFORT_LEVEL", "CODEX_TOOL_CALL_ID", "CODEX_SANDBOX", "CODEX_SANDBOX_NETWORK_DISABLED", "CODEX_CI",
}


SANDBOX_HINT = (" If this ran inside the Codex sandbox, rerun the same command with escalated permissions "
                "so the Claude CLI can reach its API.")


class DelegationError(RuntimeError):
    pass


def caller(env):
    """The agent running this script: GAME_DEV_AGENT wins over CLI markers."""
    marker = env.get("GAME_DEV_AGENT", "").strip().lower()
    if marker in ("claude", "codex"):
        return marker
    if env.get("CLAUDECODE"):
        return "claude"
    if env.get("CODEX_THREAD_ID") or env.get("CODEX_SESSION_ID"):
        return "codex"
    return None


def review_spec(cfg, kind, requested, env, which=None, require_cli=True):
    """Pick the reviewer's tool, model and effort; never the agent that runs this script.

    With require_cli=False (dry runs) a missing reviewer CLI is not an error."""
    which = which or shutil.which
    models = cfg["models"]
    preferred = models[f"{kind}_review"]
    claude = models["claude_review"]
    current = caller(env)
    tool = requested
    if tool == "auto":
        tool = {"codex": "claude", "claude": "codex"}.get(current, preferred["tool"])
    if tool == current:
        raise DelegationError(f"a {current} session must be reviewed by the other agent")
    if tool == "claude":
        spec = preferred if preferred["tool"] == "claude" else claude
    elif preferred["tool"] == "codex":
        spec = preferred
    else:
        raise DelegationError(f"models.{kind}_review is not a codex role; set its tool to codex")
    if require_cli and which(spec["tool"]) is None:
        raise DelegationError(f"{spec['tool']} CLI is not on PATH; install it or pass --reviewer")
    return dict(spec)


def executable(name, which=None, os_name=None, required=True):
    """argv prefix for a CLI. npm installs Windows CLIs as .cmd shims; run their target directly,
    never through cmd.exe, which re-parses arguments. With required=False a missing CLI yields the
    bare name (for dry runs); callers check availability before a real run."""
    path = (which or shutil.which)(name)
    if path is None:
        if not required:
            return [name]
        raise DelegationError(f"{name} CLI is not on PATH")
    shim = Path(path)
    if (os_name or os.name) != "nt" or shim.suffix.lower() not in (".cmd", ".bat"):
        return [path]
    targets = re.findall(r'"%dp0%\\([^"%]+\.(?:exe|js))"', shim.read_text(encoding="utf-8", errors="replace"))
    if not targets:
        raise DelegationError(f"refusing to run {shim} through cmd.exe: unknown shim layout")
    target = shim.parent.joinpath(*targets[-1].split("\\"))
    if not target.is_file():
        raise DelegationError(f"{shim} points to a missing file: {target}")
    if target.suffix.lower() == ".exe":
        return [str(target)]
    node = shim.parent / "node.exe"
    node_path = str(node) if node.is_file() else (which or shutil.which)("node")
    if node_path is None:
        raise DelegationError(f"{name} needs Node.js, which is not on PATH")
    return [node_path, str(target)]


def child_env(env, tool):
    clean = {k: v for k, v in env.items() if k not in SESSION_MARKERS}
    clean["GAME_DEV_AGENT"] = tool
    return clean


def resolved(paths):
    files = [Path(p).resolve() for p in paths]
    for file in files:
        if not file.is_file():
            raise DelegationError(f"missing file: {file}")
    return files


def read_text(path):
    try:
        return Path(path).read_text(encoding="utf-8")
    except OSError as error:
        raise DelegationError(f"cannot read {path}: {error}") from error


def role_prompt(name):
    path = PROMPTS / f"{name}.md"
    return read_text(path).rstrip() if path.is_file() else ""


def review_prompt(kind, root, brief, attachments):
    listed = "\n".join(f"- {p}" for p in attachments) or "- none"
    return (f"{role_prompt(kind + '_review')}\n\n# Review request\n\nRepository root: {root}\n"
            "You review in a fresh context. Stay read-only: do not edit, create, stage or commit files.\n"
            "Do the review yourself: start no subagents and no other agent CLI.\n"
            f"Attached files (open them; images must be viewed):\n{listed}\n\n{brief.strip()}\n")


def codex_command(root, spec, output, images, sandbox, overrides=()):
    command = [*executable("codex", required=False), "exec", "--model", spec["model"], *overrides,
               "-c", f"model_reasoning_effort=\"{spec['effort']}\"", "--sandbox", sandbox,
               "--disable", "hooks", "--skip-git-repo-check", "--ephemeral", "--cd", str(root),
               "--output-last-message", str(output)]
    for image in images:
        command += ["--image", str(image)]
    return [*command, "-"]  # the prompt always goes on stdin: an open terminal stdin makes exec wait


def claude_command(root, spec, attachments, settings):
    command = [*executable("claude", required=False), "-p", "--model", spec["model"], "--effort", spec["effort"],
               "--tools", "Read,Glob,Grep", "--strict-mcp-config", "--settings", str(settings),
               "--no-session-persistence", "--output-format", "json"]
    for folder in sorted({str(p.parent) for p in attachments if not p.is_relative_to(root)}):
        command += ["--add-dir", folder]
    return command


def codex_mcp_off(root, env):
    """Read-only reviews fail closed: MCP tools are not bound by the sandbox."""
    def listing(overrides):
        result = subprocess.run([*executable("codex"), *overrides, "mcp", "list", "--json"], capture_output=True, text=True,
                                encoding="utf-8", errors="replace", env=env, cwd=root, stdin=subprocess.DEVNULL)
        if result.returncode:
            raise DelegationError(f"cannot list Codex MCP servers: {result.stderr[-500:]}")
        try:
            return {s["name"]: bool(s["enabled"]) for s in json.loads(result.stdout or "[]")}
        except (json.JSONDecodeError, KeyError, TypeError) as error:
            raise DelegationError("cannot parse the Codex MCP server list") from error

    overrides = list(CODEX_LOCKDOWN)
    for name, enabled in listing(overrides).items():
        if enabled:
            if not re.fullmatch(r"[A-Za-z0-9_-]+", name):
                raise DelegationError(f"cannot disable the Codex MCP server {name!r} by name")
            overrides += ["-c", f"mcp_servers.{name}.enabled=false"]
    if left := [n for n, on in listing(overrides).items() if on]:
        raise DelegationError(f"Codex MCP servers stay enabled: {', '.join(left)}")
    return overrides


def run(command, prompt, env, root, timeout, name):
    """Run a delegated CLI; name labels errors (command[0] may be node.exe for an npm shim)."""
    process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               text=True, encoding="utf-8", errors="replace", env=env, cwd=root,
                               start_new_session=os.name != "nt")
    try:
        stdout, stderr = process.communicate(prompt, timeout=timeout)
    except subprocess.TimeoutExpired as error:
        if os.name == "nt":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
        else:
            os.killpg(process.pid, signal.SIGKILL)
        try:
            process.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            pass
        raise DelegationError(f"{name} did not finish within {timeout} s") from error
    return subprocess.CompletedProcess(command, process.returncode, stdout, stderr)


def changed_files(root):
    """{path: content hash} of what git reports as changed or untracked; None outside a git repository.

    Hashes make an edit to an already-dirty file visible as a change.
    """
    result = subprocess.run(["git", "status", "--porcelain", "--untracked-files=all"], cwd=root, capture_output=True,
                            text=True, stdin=subprocess.DEVNULL)
    if result.returncode:
        return None
    state = {}
    for line in result.stdout.splitlines():
        path = line[3:].strip().strip('"').split(" -> ")[-1]
        file = root / path
        state[path] = hashlib.sha256(file.read_bytes()).hexdigest() if file.is_file() else None
    return state


def log_path(kind):
    folder = Path(tempfile.gettempdir()) / "game-dev-delegate"
    folder.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    return folder / f"{stamp}-{kind}-{uuid.uuid4().hex[:8]}.md"


def review(args, cfg, root, env):
    spec = review_spec(cfg, args.kind, args.reviewer, env, require_cli=not args.dry_run)
    attachments = resolved(args.attach)
    prompt = review_prompt(args.kind, root, read_text(args.brief), attachments)
    output = Path(args.out).resolve() if args.out else log_path(f"{args.kind}-review")
    env = child_env(env, spec["tool"])
    label = f"{spec['tool']} {spec['model']} {spec['effort']}"
    timeout = args.timeout or cfg["timeouts"]["delegate_seconds"]
    if spec["tool"] == "codex":
        images = [p for p in attachments if p.suffix.lower() in IMAGE_SUFFIXES]
        if args.dry_run:
            return " ".join(codex_command(root, spec, output, images, "read-only", CODEX_LOCKDOWN)) + "\n"
        command = codex_command(root, spec, output, images, "read-only", codex_mcp_off(root, env))
        result = run(command, prompt, env, root, timeout, "codex")
        if result.returncode or not output.is_file() or not output.read_text(encoding="utf-8").strip():
            raise DelegationError(f"codex review failed ({result.returncode}): {result.stderr[-1500:]}")
        text = output.read_text(encoding="utf-8")
    else:
        settings = Path(tempfile.gettempdir()) / f"game-dev-claude-{uuid.uuid4().hex}.json"
        if args.dry_run:
            return " ".join(claude_command(root, spec, attachments, settings)) + "\n"
        settings.write_text(json.dumps({"disableAllHooks": True}), encoding="utf-8")
        try:
            result = run(claude_command(root, spec, attachments, settings), prompt, env, root, timeout,
                         "claude")
        finally:
            settings.unlink(missing_ok=True)
        try:
            data = json.loads(result.stdout)
        except json.JSONDecodeError as error:
            raise DelegationError(f"claude review failed ({result.returncode}): {result.stderr[-1500:]}"
                                  f"{SANDBOX_HINT}") from error
        if result.returncode or data.get("is_error") or not str(data.get("result", "")).strip():
            raise DelegationError(f"claude review failed: {data.get('result') or data.get('subtype')}{SANDBOX_HINT}")
        text = data["result"]
        output.write_text(text, encoding="utf-8")
    return f"Reviewer: {args.kind} review via {label}; saved to {output}\n\n{text.strip()}\n"


def image(args, cfg, root, env):
    spec = cfg["models"]["image"]
    if shutil.which("codex") is None and not args.dry_run:
        raise DelegationError("codex CLI is not on PATH; image generation needs Codex")
    out = Path(args.out).resolve()
    allowed = (root / cfg["paths"]["generated_art"]).resolve()
    if not allowed.is_relative_to(root):
        raise DelegationError(f"paths.generated_art must be inside the project: {allowed}")
    if out.suffix.lower() != ".png":
        raise DelegationError(f"output must end in .png: {out}")
    if not out.is_relative_to(allowed):
        raise DelegationError(f"output must be under {allowed} (paths.generated_art)")
    record = out.with_suffix(".prompt.md")
    for existing in (out, record):
        if existing.exists():
            raise DelegationError(f"refusing to overwrite {existing}")
    references = resolved(args.ref)
    prompt_text = read_text(args.prompt)
    part = out.with_name(out.name + ".part")
    rel_part = part.relative_to(root).as_posix()
    prompt = (f"{role_prompt('image')}\n\nGenerate exactly one image with your image generation tool from the "
              f"prompt between the markers. Save it as a PNG at this path, relative to the current directory: "
              f"{rel_part}\nKeep the .part name exactly. Do not create, change or delete any other file. "
              f"Do not ask questions.\nReference images, in order: "
              f"{', '.join(p.name for p in references) or 'none'}\n\n--- PROMPT ---\n{prompt_text.strip()}\n"
              "--- END PROMPT ---\n")
    generator = f"Generator: codex {spec['model']} {spec['effort']}\n"
    if args.dry_run:
        return generator + " ".join(codex_command(root, spec, log_path("image"), references, "workspace-write",
                                                   CODEX_LOCKDOWN)) + "\n"
    env = child_env(env, "codex")
    command = codex_command(root, spec, log_path("image"), references, "workspace-write", codex_mcp_off(root, env))
    out.parent.mkdir(parents=True, exist_ok=True)
    part.unlink(missing_ok=True)
    before = changed_files(root)
    result = run(command, prompt, env, root, args.timeout or cfg["timeouts"]["delegate_seconds"], "codex")
    if result.returncode or not part.is_file() or part.read_bytes()[:8] != PNG_SIGNATURE:
        part.unlink(missing_ok=True)
        raise DelegationError(f"codex wrote no PNG to {part} ({result.returncode}): {result.stderr[-1500:]}")
    lines = [f"# Prompt for {out.name}", "", f"- model: {spec['model']}", f"- effort: {spec['effort']}",
             f"- generated: {datetime.date.today().isoformat()}"]
    lines += [f"- reference image: {p.relative_to(root) if p.is_relative_to(root) else p.name}" for p in references]
    record.write_text("\n".join(lines) + "\n\n" + prompt_text.strip() + "\n", encoding="utf-8")
    part.rename(out)
    expected = {p.relative_to(root).as_posix() for p in (out, record, part)}
    after = changed_files(root) if before is not None else {}
    extra = sorted(p for p, digest in after.items() if p not in expected and before.get(p, "") != digest)
    if extra:
        raise DelegationError(f"image saved to {out}, but Codex also changed: {', '.join(extra[:20])}; "
                              "review and revert those changes")
    return f"{generator}{out}\n"


def check(args, cfg, root, env):
    rows = [f"caller: {caller(env) or 'unknown'}"]
    for tool in ("codex", "claude"):
        rows.append(f"{tool}: {'found' if shutil.which(tool) else 'missing'}")
    for role, spec in cfg["models"].items():
        rows.append(f"models.{role}: {spec['tool']} {spec['model']} {spec['effort']}")
    rows.append(f"paths.generated_art: {cfg['paths']['generated_art']}")
    return "\n".join(rows) + "\n"


def parser():
    root = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    root.add_argument("--project", help="project root (default: nearest folder with game-dev.json)")
    commands = root.add_subparsers(dest="command", required=True)
    commands.add_parser("check", help="show the configured roles and which CLIs are available")
    img = commands.add_parser("image", help="generate one PNG with Codex")
    img.add_argument("--out", required=True)
    img.add_argument("--prompt", required=True, help="Markdown or text file with the image prompt")
    img.add_argument("--ref", action="append", default=[], help="reference image, in order (repeatable)")
    rev = commands.add_parser("review", help="independent read-only review")
    rev.add_argument("kind", choices=("code", "visual"))
    rev.add_argument("--brief", required=True, help="Markdown file: what changed, what to judge, acceptance")
    rev.add_argument("--attach", action="append", default=[], help="diff, render or reference (repeatable)")
    rev.add_argument("--out", help="where to save the review (default: system temp folder)")
    rev.add_argument("--reviewer", choices=("auto", "codex", "claude"), default="auto",
                     help="reviewer CLI; auto picks the agent that is not running this script")
    for sub in (img, rev):
        sub.add_argument("--timeout", type=int, help="seconds (default: timeouts.delegate_seconds)")
        sub.add_argument("--dry-run", action="store_true")
    return root


def main(argv=None, env=None):
    for stream in (sys.stdout, sys.stderr):
        if isinstance(stream, io.TextIOWrapper):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = parser().parse_args(argv)
    env = dict(os.environ if env is None else env)
    try:
        cfg, root = gamedev_config.load(args.project)
        handler = {"check": check, "image": image, "review": review}[args.command]
        sys.stdout.write(handler(args, cfg, root, env))
    except (DelegationError, gamedev_config.ConfigError) as error:
        print(f"delegate: {error}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
