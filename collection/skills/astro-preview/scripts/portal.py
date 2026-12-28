#!/usr/bin/env python3
"""Astro Preview portal upkeep for a project: manifest, wiki pages, the wiki hook and the wiki updater.

Standard library only. The wiki lives in the project (`docs/wiki/*.md` by default) next to `.astro/portal.json`;
Astro Preview only reads them. `update` runs a cheaper Claude model in a throw-away snapshot of HEAD, copies back
only the wiki folder and commits it alone, so user work in the checkout is never touched.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

MANIFEST = Path(".astro") / "portal.json"
STATE = ".state.json"
DEFAULT_MODEL = "claude-sonnet-5-6"
EFFORTS = ("low", "medium", "high")
# Each project gets its own marked block, so several projects in one repository keep their hooks.
HOOK_BEGIN = "# >>> astro-preview wiki"
HOOK_END = "# <<< astro-preview wiki"
HOOKS = ("post-commit", "post-merge")
SKILL_DIR = Path(__file__).resolve().parents[1]
LOCK_TTL = 2 * 3600
# Category, subcategory, page, and one level to spare; Astro Preview reads no deeper.
WIKI_DEPTH = 4
AGENT_TIMEOUT = 30 * 60

TEMPLATES = {
    "game": [
        ("01-idea", "Idea", "Pitch: what the game is, who it is for and why it is fun."),
        ("02-concepts", "Concepts & Art", "Setting, visual style, key references and the vocabulary of the world."),
        ("03-mechanics", "Core Mechanics", "Player verbs, rules, resources, win and loss conditions."),
        ("04-game-loop", "Game Loop", "Moment-to-moment, session and long-term loops; progression."),
        ("05-entities", "Characters & Entities", "A category: subfolders per kind (units, enemies, weapons, items), one page per thing."),
        ("06-levels", "Levels & World", "Maps, levels and environments and how they are built; one subpage per level."),
        ("07-controls", "Controls", "Input scheme per platform."),
        ("08-audio", "Audio", "Audio direction and where the approved sounds live."),
        ("09-technology", "Technology", "Engine, stack, project structure, how to build and run."),
    ],
    "app": [
        ("01-idea", "Idea", "What the application is for, who uses it and why."),
        ("02-concepts", "Domain Concepts", "The things the application operates on and their relationships."),
        ("03-features", "Features", "Capabilities available today."),
        ("04-user-flows", "User Flows", "The main scenarios step by step."),
        ("05-architecture", "Architecture", "Modules, data flow, storage and runtime boundaries."),
        ("06-technology", "Technology", "Stack, project structure, how to build and run."),
    ],
}


class PortalError(Exception):
    pass


# ---------------------------------------------------------------- helpers

def git(root: Path, *args: str, check: bool = True, env: dict | None = None) -> str:
    result = subprocess.run(["git", "-C", str(root), *args], capture_output=True, text=True,
                            env={**os.environ, **(env or {})})
    if check and result.returncode:
        raise PortalError(f"git {' '.join(args)}: {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout.strip() if result.returncode == 0 else ""


def relative_ok(value: str) -> bool:
    return (bool(value) and len(value) <= 256 and "\\" not in value and not value.startswith("/")
            and all(part and not part.startswith(".") and part != ".." for part in value.split("/")))


def project_root(path: str | None, create: bool = False) -> Path:
    """The project folder: the one given (as Astro registers it), or the nearest folder up to the git top level
    that holds a manifest. A project may be a subfolder of its repository."""
    start = Path(path or os.getcwd()).resolve()
    if create or (start / MANIFEST).is_file():
        return start
    top = git(start, "rev-parse", "--show-toplevel", check=False)
    if top:
        for folder in [start, *start.parents]:
            if (folder / MANIFEST).is_file():
                return folder
            if folder == Path(top).resolve():
                break
    return start


def read_manifest_raw(root: Path) -> dict | None:
    path = root / MANIFEST
    if not path.is_file() or path.is_symlink():
        return None
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise PortalError(f"{MANIFEST}: invalid JSON ({error})") from error
    if not isinstance(value, dict):
        raise PortalError(f"{MANIFEST}: must be a JSON object")
    return value


def load_manifest(root: Path) -> dict | None:
    """The manifest with defaults, validated like Astro Preview's reader; None when the project has none."""
    raw = read_manifest_raw(root)
    if raw is None:
        return None
    if raw.get("version", 1) != 1:
        raise PortalError(f"{MANIFEST}: unsupported version")
    if raw.get("type") not in TEMPLATES:
        raise PortalError(f"{MANIFEST}: type must be game or app")
    data = {"version": 1, "type": raw["type"], "wiki": raw.get("wiki", "docs/wiki"),
            "sounds": raw.get("sounds", []), "autoUpdate": raw.get("autoUpdate", True),
            "model": raw.get("model", DEFAULT_MODEL), "effort": raw.get("effort", "medium")}
    if "title" in raw:
        data["title"] = raw["title"]
    if "run" in raw:
        data["run"] = raw["run"]
    if not relative_ok(data["wiki"]):
        raise PortalError(f"{MANIFEST}: wiki must be a relative path")
    if not isinstance(data["sounds"], list) or len(data["sounds"]) > 16 or \
            not all(isinstance(s, str) and relative_ok(s) for s in data["sounds"]):
        raise PortalError(f"{MANIFEST}: sounds must be relative paths")
    if "run" in data and (not isinstance(data["run"], str) or not data["run"].strip() or len(data["run"]) > 500
                          or "\n" in data["run"] or "\r" in data["run"]):
        raise PortalError(f"{MANIFEST}: run must be one line")
    if not isinstance(data["autoUpdate"], bool):
        raise PortalError(f"{MANIFEST}: autoUpdate must be true or false")
    if not isinstance(data["model"], str) or not re.fullmatch(r"[a-z0-9][a-z0-9.-]{0,63}", data["model"]):
        raise PortalError(f"{MANIFEST}: model is invalid")
    if data["effort"] not in EFFORTS:
        raise PortalError(f"{MANIFEST}: effort must be low, medium or high")
    return data


def require_manifest(root: Path) -> dict:
    manifest = load_manifest(root)
    if manifest is None:
        raise PortalError(f"No {MANIFEST} in {root}; run `portal.py init --type game|app` first")
    return manifest


def write_json(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    tmp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    os.replace(tmp, path)


def read_state(root: Path, manifest: dict) -> dict:
    try:
        value = json.loads((root / manifest["wiki"] / STATE).read_text(encoding="utf-8"))
        return value if isinstance(value, dict) else {}
    except (OSError, ValueError):
        return {}


def wiki_pages(root: Path, manifest: dict) -> list[Path]:
    """Pages relative to the wiki folder; `units/scout.md` is a subpage of `units.md`."""
    folder = root / manifest["wiki"]
    pages = []
    for parent, folders, names in os.walk(folder):
        here = Path(parent).relative_to(folder)
        folders[:] = [f for f in folders if not f.startswith(".") and len(here.parts) + 2 <= WIKI_DEPTH]
        pages += [here / n for n in names if n.lower().endswith(".md") and not n.startswith(".")
                  and (folder / here / n).is_file() and not (folder / here / n).is_symlink()]
    return sorted(pages, key=lambda p: p.with_suffix("").parts)


def changes_since(root: Path, manifest: dict, base: str | None) -> list[str] | None:
    """One-line commits after `base` that touch anything outside the wiki; None when `base` is unknown."""
    if not isinstance(base, str) or not re.fullmatch(r"[0-9a-f]{7,64}", base):
        return None
    if subprocess.run(["git", "-C", str(root), "merge-base", "--is-ancestor", base, "HEAD"],
                      capture_output=True).returncode:
        return None
    out = git(root, "log", "--format=%h %s", f"{base}..HEAD", "--", ".", f":(exclude){manifest['wiki']}",
              check=False)
    return [line for line in out.splitlines() if line]


def stale(root: Path, manifest: dict) -> bool | None:
    commit = read_state(root, manifest).get("commit")
    if not isinstance(commit, str) or not git(root, "rev-parse", "HEAD", check=False):
        return None
    changes = changes_since(root, manifest, commit)
    return None if changes is None else bool(changes)


def common_git_dir(root: Path) -> Path:
    return Path(git(root, "rev-parse", "--path-format=absolute", "--git-common-dir"))


def hooks_dir(root: Path) -> Path:
    return Path(git(root, "rev-parse", "--path-format=absolute", "--git-path", "hooks"))


# ---------------------------------------------------------------- init / toggle

def cmd_init(args) -> int:
    root = project_root(args.project, create=True)
    if args.type not in TEMPLATES:
        raise PortalError("--type must be game or app")
    wiki = args.wiki or "docs/wiki"
    sounds = [s.strip() for s in (args.sounds or "").split(",") if s.strip()]
    if not relative_ok(wiki) or not all(relative_ok(s) for s in sounds):
        raise PortalError("--wiki and --sounds must be relative paths inside the project")
    if args.run and ("\n" in args.run or "\r" in args.run or len(args.run) > 500):
        raise PortalError("--run must be one line")
    created = []
    manifest_path = root / MANIFEST
    if not manifest_path.exists():
        data = {"version": 1, "type": args.type}
        if args.title:
            data["title"] = args.title
        data.update({"wiki": wiki, "sounds": sounds})
        if args.run:
            data["run"] = args.run
        data.update({"autoUpdate": True, "model": DEFAULT_MODEL, "effort": "medium"})
        write_json(manifest_path, data)
        created.append(str(MANIFEST))
    manifest = require_manifest(root)
    folder = root / manifest["wiki"]
    folder.mkdir(parents=True, exist_ok=True)
    for slug, title, hint in TEMPLATES[manifest["type"]]:
        page = folder / f"{slug}.md"
        if not page.exists():
            page.write_text(f"# {title}\n\n_To fill: {hint}_\n", encoding="utf-8")
            created.append(str(page.relative_to(root)))
    print("\n".join(created) if created else "Nothing to create; the portal files already exist.")
    return 0


def set_auto_update(root: Path, value: bool) -> None:
    raw = read_manifest_raw(root)
    if raw is None:
        raise PortalError(f"No {MANIFEST} in {root}")
    raw["autoUpdate"] = value
    write_json(root / MANIFEST, raw)


def cmd_enable(args) -> int:
    set_auto_update(project_root(args.project), True)
    print("Wiki auto-update enabled")
    return 0


def cmd_disable(args) -> int:
    set_auto_update(project_root(args.project), False)
    print("Wiki auto-update disabled")
    return 0


# ---------------------------------------------------------------- hooks

def shell_quote(value: str) -> str:
    return "'" + value.replace("'", "'\\''") + "'"


def hook_line(root: Path) -> str:
    script = shell_quote(os.path.abspath(__file__))
    return (f"[ -f {script} ] && python3 {script} update --project {shell_quote(str(root))} "
            f"--hook --background >/dev/null 2>&1 || true")


def markers(root: Path) -> tuple[str, str]:
    root = root.resolve()
    return f"{HOOK_BEGIN} {root} >>>", f"{HOOK_END} {root} <<<"


def hook_block(root: Path) -> str:
    begin, end = markers(root)
    return (f"{begin}\n"
            f"# Updates the wiki in the background after commits and merges on main (portal.py; see SKILL.md).\n"
            f"{hook_line(root)}\n"
            f"{end}\n")


def strip_block(text: str, root: Path) -> str:
    begin, end = markers(root)
    return re.sub(rf"\n?{re.escape(begin)}\n.*?{re.escape(end)}\n?", "\n", text, flags=re.S).rstrip("\n") \
        + ("\n" if text.strip() else "")


def cmd_hook(args) -> int:
    root = project_root(args.project)
    folder = hooks_dir(root)
    if args.action == "install" and not args.force:
        managed = git(root, "config", "--get", "core.hooksPath", check=False)
        if managed:
            raise PortalError(f"core.hooksPath is set to {managed} (a hook manager); add this line to its "
                              f"post-commit and post-merge hooks instead, or pass --force:\n{hook_line(root)}")
        for name in HOOKS:
            path = folder / name
            first = path.read_text(encoding="utf-8").split("\n", 1)[0] if path.is_file() else ""
            if first.startswith("#!") and not re.search(r"\b(sh|bash|zsh|dash)\b", first):
                raise PortalError(f"{path} is not a shell script ({first}); call this from it instead, or pass "
                                  f"--force:\n{hook_line(root)}")
    folder.mkdir(parents=True, exist_ok=True)
    for name in HOOKS:
        path = folder / name
        text = path.read_text(encoding="utf-8") if path.exists() else ""
        mine = markers(root)[0] in text
        base = strip_block(text, root) if mine else text
        if args.action == "install":
            if not base.strip():
                base = "#!/bin/sh\n"
            path.write_text(base.rstrip("\n") + "\n" + hook_block(root), encoding="utf-8")
            path.chmod(path.stat().st_mode | 0o111)
        elif mine:
            if base.strip() in ("", "#!/bin/sh"):
                path.unlink()
            else:
                path.write_text(base, encoding="utf-8")
    print(f"Hooks {'installed' if args.action == 'install' else 'removed'} in {folder}")
    return 0


def hook_installed(root: Path) -> bool:
    try:
        folder = hooks_dir(root)
    except PortalError:
        return False
    begin = markers(root)[0]
    return any((folder / n).is_file() and begin in (folder / n).read_text(encoding="utf-8") for n in HOOKS)


# ---------------------------------------------------------------- update

def build_prompt(root: Path, manifest: dict, full: bool = False) -> str:
    wiki = manifest["wiki"]
    pages = [f"{wiki}/{p.as_posix()}" for p in wiki_pages(root, manifest)]
    state = read_state(root, manifest)
    changes = None if full else changes_since(root, manifest, state.get("commit"))
    sections = "\n".join(f"- {slug}.md: {title} ({hint})" for slug, title, hint in TEMPLATES[manifest["type"]])
    if changes is None:
        scope = ("This is the first update (or the previous one is unknown): read the README, the docs and the "
                 "source tree and fill every page from what the project really contains.")
    else:
        listed = "\n".join(changes[:200]) or "(none)"
        stat = git(root, "diff", "--stat", f"{state['commit']}..HEAD", "--", ".", f":(exclude){wiki}", check=False)
        stat = "\n".join(stat.splitlines()[:300])
        scope = ("Update the wiki for the commits made since the last update. Read the changed files to understand "
                 f"them.\n\nCommits:\n{listed}\n\nChanged files:\n{stat}")
    kind = "game" if manifest["type"] == "game" else "application"
    return f"""You maintain the project wiki of this {kind} for the Astro Preview portal.

The current directory is a read-only snapshot of the repository at HEAD. Edit only Markdown files inside `{wiki}/`;
anything else you change is discarded. Do not create, delete or modify files outside `{wiki}/`.

Wiki pages now:
{chr(10).join(pages) or '(none)'}

Expected sections for a {kind} (the top level of the wiki, keep the file names):
{sections}

Structure: categories, subcategories inside them, then pages. `X.md` is the page of a section and the folder `X/`
beside it holds its subpages, for example `05-entities.md`, `05-entities/units.md`, `05-entities/units/scout.md`.
- Every single thing has its own page inside its section: one page per unit, enemy, weapon, item or level. It is
  never at the top level and never one long list on a shared page.
- A category or subcategory may have pages of its own beside its subfolders. At most {WIKI_DEPTH} levels in all.
- A section's page says what the section is, in a few lines, with at most one picture. Do not list or link its
  subpages: the portal shows them as cards, each with the first picture of its page.
- If the pages above break this, move them now, text and pictures included. To move a page, write the new one first,
  then leave the old file empty; the updater removes it. Paths are relative to the page, so a deeper page needs more
  `../`, and links to a moved page need its new path. Leave pages that a project tool generates ("Generated by ...")
  or that code outside the wiki uses (search for the file name) where they are.

{scope}

Rules:
- Write in English, concise and factual. Describe what the project contains today; never invent features.
- Keep every page under 8,000 characters; link to the project's own docs instead of copying them.
- Prefer the existing pages for topics; add a page for every new unit, enemy, weapon, item or level.
- Each page starts with a `# Title` heading. Replace `_To fill: ..._` placeholders once the facts are known; leave
  a page's placeholder when the project has nothing on that topic yet.
- Keep existing accurate text; update what changed; remove what is no longer true.
- Show the {kind}, do not only describe it. Embed the project's real visuals with Markdown image syntax and paths
  relative to the page, one per line, for example `![Hero concept](../../art/concepts/hero.png)`; wrap a path that
  contains spaces or punctuation such as ! [ ] ( ) in angle brackets: `![Key art](<../../art/key art.png>)`. Images (.png .jpg .jpeg .webp .gif) show
  at full size; 3D models (.glb .gltf .blend .fbx .obj) show as preview cards. Consecutive image lines without blank
  lines between them form a gallery. Give every image a short caption as its alt text.
- Use only files that exist in the repository: find them with Glob (for example `**/*.{{png,jpg,webp,glb,blend}}`)
  and skip hidden, build and dependency folders (node_modules, dist, .godot, .git). Prefer final or approved art
  over experiments; pick a representative set of up to about 12 per page.
- Visuals belong on Concepts & Art (concept art, key art, style references, palette), Characters & Entities (each
  character, unit, enemy or item on its own page, its best sprite, render or model first) and Levels & World (maps, environments, tiles,
  screenshots); add a screenshot to the Idea page when one exists. For an application use screenshots and diagrams.
- Do not touch `{wiki}/{STATE}`; it is written for you.
- Reply with one short line saying which pages changed.
"""


def agent_command(manifest: dict, prompt: str) -> list[str]:
    wiki = manifest["wiki"]
    return [os.environ.get("ASTRO_CLAUDE", "claude"), "-p", prompt,
            "--model", manifest["model"], "--effort", manifest["effort"],
            "--no-session-persistence", "--disallowedTools", "WebFetch", "WebSearch", "Bash",
            "--allowedTools", "Read", "Glob", "Grep", f"Edit({wiki}/**)"]


def lock_path(root: Path) -> Path:
    """One lock per project, so projects sharing a repository update independently."""
    key = hashlib.sha256(str(root.resolve()).encode()).hexdigest()[:12]
    return common_git_dir(root) / f"astro-wiki-{key}.lock"


class Lock:
    def __init__(self, root: Path):
        self.path = lock_path(root)
        self.held = False

    def __enter__(self):
        for _ in range(2):
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
                os.write(fd, str(os.getpid()).encode())
                os.close(fd)
                self.held = True
                return self
            except FileExistsError:
                try:
                    if time.time() - self.path.stat().st_mtime > LOCK_TTL:
                        self.path.unlink()
                        continue
                except FileNotFoundError:
                    continue
                return self
        return self

    def __exit__(self, *exc):
        if self.held:
            self.path.unlink(missing_ok=True)


def wiki_dirty(root: Path, wiki: str) -> bool:
    return bool(git(root, "status", "--porcelain", "--untracked-files=all", "--", wiki, check=False))


def sync_wiki(source: Path, target: Path, tracked: set[Path], sections: set[Path],
              journal: list[tuple[Path, bytes | None]]) -> None:
    """Copy the agent's regular files into the checkout, recording original contents in `journal` before each
    change. Only files tracked at the snapshot's commit may be deleted; ignored or untracked files and anything
    behind a symlink in the checkout are left alone."""

    def behind_symlink(rel: Path) -> bool:
        return any((target / Path(*rel.parts[:i])).is_symlink() for i in range(1, len(rel.parts) + 1))

    files = {p.relative_to(source) for p in source.rglob("*") if p.is_file() and not p.is_symlink()
             and p.name != STATE}
    # The agent cannot delete files: a page it left empty has moved. Without as many new pages, or for a main
    # section, the text may be lost, so the old page stays as it was.
    empty = {p for p in files if p.suffix.lower() == ".md" and not (source / p).read_bytes().strip()}
    wanted = files - empty
    kept = empty & sections if len((empty & tracked) - sections) <= len(wanted - tracked) else empty
    for rel in sorted(tracked - wanted - kept):
        path = target / rel
        if path.name != STATE and not behind_symlink(rel) and path.is_file():
            journal.append((path, path.read_bytes()))
            path.unlink()
    for rel in sorted(wanted):
        if behind_symlink(rel):
            continue
        dest = target / rel
        journal.append((dest, dest.read_bytes() if dest.is_file() else None))
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source / rel, dest)


def roll_back(journal: list[tuple[Path, bytes | None]]) -> None:
    for path, original in reversed(journal):
        if original is None:
            path.unlink(missing_ok=True)
        else:
            path.write_bytes(original)


def git_state(root: Path) -> tuple[str, str, bool]:
    """Branch (empty when detached), HEAD and whether a merge or rebase is in progress."""
    g = Path(git(root, "rev-parse", "--path-format=absolute", "--git-dir"))
    busy = (g / "rebase-merge").exists() or (g / "rebase-apply").exists() or (g / "MERGE_HEAD").exists()
    return git(root, "symbolic-ref", "--quiet", "--short", "HEAD", check=False), git(root, "rev-parse", "HEAD"), busy


def ensure_unchanged(root: Path, wiki: str, branch: str, head: str) -> None:
    """The checkout may have moved on while the agent worked; never overwrite or misplace someone's work."""
    now_branch, now_head, busy = git_state(root)
    if busy:
        raise PortalError("a merge or rebase started during the update; nothing was written")
    if now_branch != branch or (not branch and now_head != head):
        raise PortalError("the branch changed during the update; nothing was written")
    if subprocess.run(["git", "-C", str(root), "diff", "--quiet", head, "HEAD", "--", wiki]).returncode:
        raise PortalError(f"{wiki} was committed during the update; nothing was written")
    if wiki_dirty(root, wiki):
        raise PortalError(f"{wiki} changed during the update; nothing was written")


def hook_allowed(root: Path, manifest: dict | None) -> str | None:
    """Why the hook must not run now, or None."""
    if os.environ.get("ASTRO_WIKI_HOOK") or os.environ.get("ROADMAP_HOOK"):
        return "nested hook call"
    if manifest is None or not manifest["autoUpdate"]:
        return "auto-update is off"
    gd = git(root, "rev-parse", "--path-format=absolute", "--git-dir", check=False)
    if not gd or gd != str(common_git_dir(root)):
        return "not the main checkout"
    if git(root, "symbolic-ref", "--quiet", "--short", "HEAD", check=False) not in ("main", "master"):
        return "not on main"
    g = Path(gd)
    if (g / "rebase-merge").exists() or (g / "rebase-apply").exists() or (g / "MERGE_HEAD").exists():
        return "rebase or merge in progress"
    return None


def update_once(root: Path, manifest: dict, commit: bool, full: bool = False) -> bool:
    """Runs one update; returns True when the wiki was rewritten."""
    wiki = manifest["wiki"]
    branch, head, _ = git_state(root)
    state = read_state(root, manifest)
    changes = changes_since(root, manifest, state.get("commit"))
    if changes == [] and not full:
        print("Wiki is up to date")
        return False
    if wiki_dirty(root, wiki):
        raise PortalError(f"{wiki} has uncommitted changes; commit or discard them before updating the wiki")
    prompt = build_prompt(root, manifest, full)
    prefix = git(root, "rev-parse", "--show-prefix", check=False)
    snapshot = Path(tempfile.mkdtemp(prefix="astro-wiki-"))
    worktree = snapshot / "repo"
    quiet = {"GIT_LFS_SKIP_SMUDGE": "1"}
    try:
        # No LFS downloads and no project checkout hooks for the throw-away snapshot.
        git(root, "-c", "core.hooksPath=/dev/null", "worktree", "add", "--detach", "-q", str(worktree), head,
            env=quiet)
        project = worktree / prefix
        result = subprocess.run(agent_command(manifest, prompt), cwd=project, capture_output=True, text=True,
                                stdin=subprocess.DEVNULL,
                                timeout=AGENT_TIMEOUT, env={**os.environ, "ASTRO_WIKI_HOOK": "1"})
        if result.returncode:
            raise PortalError(f"Wiki agent failed ({result.returncode}): "
                              f"{result.stdout[-1500:].strip()}\n{result.stderr[-1500:].strip()}")
        print(result.stdout.strip()[-1000:])
        tracked = {Path(p).relative_to(wiki) for p in git(root, "ls-tree", "-r", "-z", "--name-only", head, "--",
                                                          wiki, check=False).split("\0") if p}
        sections = {Path(f"{slug}.md") for slug, _, _ in TEMPLATES[manifest["type"]]}
        ensure_unchanged(root, wiki, branch, head)
        state_path = root / wiki / STATE
        journal: list[tuple[Path, bytes | None]] = []
        try:
            sync_wiki(project / wiki, root / wiki, tracked, sections, journal)
            journal.append((state_path, state_path.read_bytes() if state_path.is_file() else None))
            write_json(state_path, {"commit": head,
                                    "updatedAt": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
                                    "model": manifest["model"], "effort": manifest["effort"]})
            if commit:
                env = {"ASTRO_WIKI_HOOK": "1"}
                git(root, "add", "--all", "--", wiki, env=env)
                # An ignore rule such as `units/` must not drop a page that has just moved there.
                written = [str(path.relative_to(root)) for path, original in journal
                           if original is None and path.is_file()]
                if written:
                    git(root, "add", "--force", "--", *written, env=env)
                if subprocess.run(["git", "-C", str(root), "diff", "--cached", "--quiet", "HEAD", "--",
                                   wiki]).returncode:
                    git(root, "commit", "--no-verify", "-q", "-m", f"Wiki: update for {head[:7]}", "--", wiki,
                        env=env)
                    print(f"Committed the wiki update for {head[:7]}")
        except BaseException:
            # Put back exactly what this run wrote so the next run is not blocked by half-written files.
            roll_back(journal)
            if commit:
                git(root, "reset", "-q", "--", wiki, check=False)
            raise
    finally:
        git(root, "worktree", "remove", "--force", str(worktree), check=False)
        shutil.rmtree(snapshot, ignore_errors=True)
    return True


def cmd_update(args) -> int:
    root = project_root(args.project)
    if args.hook:
        try:
            manifest = load_manifest(root)
        except PortalError:
            return 0
        reason = hook_allowed(root, manifest)
        if reason:
            return 0
        if changes_since(root, manifest, read_state(root, manifest).get("commit")) == []:
            return 0
        if args.background:
            log = common_git_dir(root) / "astro-wiki.log"
            with open(log, "a", encoding="utf-8") as out:
                out.write(f"--- {dt.datetime.now().isoformat(timespec='seconds')} update\n")
                out.flush()
                subprocess.Popen([sys.executable, os.path.abspath(__file__), "update", "--hook",
                                  "--project", str(root)], cwd=root, stdin=subprocess.DEVNULL, stdout=out,
                                 stderr=subprocess.STDOUT, start_new_session=True)
            return 0
    else:
        manifest = require_manifest(root)
    with Lock(root) as lock:
        if not lock.held:
            print("Another wiki update is running")
            return 0
        # Commits made while the agent worked are picked up by another round.
        for round_ in range(3):
            if args.hook and hook_allowed(root, load_manifest(root)):
                return 0
            # Only the first round rebuilds everything; later rounds catch commits made meanwhile.
            if not update_once(root, manifest, commit=not args.no_commit, full=args.full and round_ == 0):
                break
            if args.no_commit:
                break
    return 0


# ---------------------------------------------------------------- status / register

def cmd_status(args) -> int:
    root = project_root(args.project)
    manifest = load_manifest(root)
    data = {"root": str(root), "manifest": manifest, "hook": hook_installed(root),
            "pages": [p.as_posix() for p in wiki_pages(root, manifest)] if manifest else [],
            "stale": stale(root, manifest) if manifest else None,
            "state": read_state(root, manifest) if manifest else {}}
    if args.json:
        print(json.dumps(data, indent=2))
    else:
        print(f"Project: {root}")
        if not manifest:
            print(f"No {MANIFEST}")
            return 0
        print(f"Type: {manifest['type']}; wiki: {manifest['wiki']} ({len(data['pages'])} pages)")
        print(f"Auto-update: {'on' if manifest['autoUpdate'] else 'off'}; hook: "
              f"{'installed' if data['hook'] else 'not installed'}; model: {manifest['model']} ({manifest['effort']})")
        print(f"Stale: {data['stale']}")
    return 0


def astro_root(explicit: str | None) -> Path:
    """The Astro Preview checkout: --astro-dir, then $ASTRO_PREVIEW_DIR, then the checkout this skill lives in."""
    value = explicit or os.environ.get("ASTRO_PREVIEW_DIR")
    if value:
        return Path(value).expanduser().resolve()
    inside = SKILL_DIR.parents[2]
    if (inside / "bin" / "viewer.mjs").is_file():
        return inside
    raise PortalError("Astro Preview checkout unknown; pass --astro-dir or set ASTRO_PREVIEW_DIR")


def cmd_register(args) -> int:
    root = project_root(args.project)
    name = args.name or (load_manifest(root) or {}).get("title") or root.name
    cli = astro_root(args.astro_dir) / "bin" / "viewer.mjs"
    if not cli.is_file():
        raise PortalError(f"Astro Preview CLI not found at {cli}; pass --astro-dir or set ASTRO_PREVIEW_DIR")
    return subprocess.run(["node", str(cli), "project", "add", name, "--root", str(root), "--json"]).returncode


# ---------------------------------------------------------------- main

# Hooks run with these set relative to the checkout; they would redirect every git call made here.
HOOK_GIT_ENV = ("GIT_DIR", "GIT_INDEX_FILE", "GIT_WORK_TREE", "GIT_PREFIX", "GIT_COMMON_DIR",
                "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_QUARANTINE_PATH")


def main(argv: list[str] | None = None) -> int:
    for key in HOOK_GIT_ENV:
        os.environ.pop(key, None)
    parser = argparse.ArgumentParser(prog="portal.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    def command(name, func, help_text):
        p = sub.add_parser(name, help=help_text)
        p.set_defaults(func=func)
        p.add_argument("--project", help="project folder (default: the current git repository)")
        return p

    p = command("init", cmd_init, "create .astro/portal.json and wiki template pages (never overwrites)")
    p.add_argument("--type", required=True)
    p.add_argument("--title")
    p.add_argument("--wiki")
    p.add_argument("--sounds", help="comma-separated approved audio folders")
    p.add_argument("--run", help="run command, executed from the project root")
    command("enable", cmd_enable, "turn wiki auto-update on")
    command("disable", cmd_disable, "turn wiki auto-update off")
    p = command("hook", cmd_hook, "install or remove the post-commit/post-merge wiki hook")
    p.add_argument("action", choices=("install", "remove"))
    p.add_argument("--force", action="store_true", help="install despite core.hooksPath or a non-sh hook")
    p = command("update", cmd_update, "update the wiki now with the manifest's model")
    p.add_argument("--hook", action="store_true", help="hook mode: only on main in the main checkout")
    p.add_argument("--background", action="store_true", help="with --hook: detach and log to .git/astro-wiki.log")
    p.add_argument("--no-commit", action="store_true", help="write the pages without committing them")
    p.add_argument("--full", action="store_true", help="rewrite the whole wiki from the repository, even if up to date")
    p = command("status", cmd_status, "show manifest, hook and staleness")
    p.add_argument("--json", action="store_true")
    p = command("register", cmd_register, "register the project in Astro Preview's catalog")
    p.add_argument("--name")
    p.add_argument("--astro-dir", help="Astro Preview checkout (default: $ASTRO_PREVIEW_DIR)")
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except PortalError as error:
        print(f"portal.py: {error}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
