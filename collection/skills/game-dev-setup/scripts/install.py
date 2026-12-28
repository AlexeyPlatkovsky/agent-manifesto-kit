"""Apply the approved game-dev setup to a project. Idempotent; --dry-run writes nothing.

    python3 install.py --project DIR --engine godot|threejs|other [--genre G] [--phase P]
        [--balance json|xlsx] [--commit on-request|after-checks] [--preview in-game|web-page]
        [--test-range required|optional|none] [--lint-command CMD] [--test-command CMD] [--run-command CMD]
        [--dry-run] [--force | --force-file PATH ...]

1. Copies the runtime (gamedev_config, delegate, balance, pyramid, instruction_size, code_size, check
   and prompts/) into tools/game-dev/. A copy that differs from this kit version is reported and
   kept: the project may have adapted it. --force-file replaces one file, --force all of them.
2. Writes game-dev.json when it is missing; an existing file is never rewritten, only reported.
   Flags fill the new file; values not given use the defaults.
3. Writes or replaces the marked game-dev section in AGENTS.md from assets/agents-section.md,
   filled from game-dev.json. Text outside the markers is never changed.
4. Creates the Claude Code adapter that imports AGENTS.md when it is missing; an existing one
   without the import is reported as a conflict and never edited (merge the import by hand).
Prints one line per action: add / update / keep / skip / conflict.
"""

import argparse
import filecmp
import json
import re
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ASSETS = HERE.parent / "assets"
sys.path.insert(0, str(HERE))
import gamedev_config  # noqa: E402

RUNTIME = ("gamedev_config.py", "delegate.py", "balance.py", "pyramid.py", "instruction_size.py", "code_size.py",
           "check.py")
SECTION = re.compile(r"<!-- game-dev:begin.*?<!-- game-dev:end -->\n?", re.S)
CLAUDE_ADAPTER = "CLAUDE" + ".md"
COMMIT_TEXT = {
    "on-request": "only when the user asks; never push without an explicit request.",
    "after-checks": "commit each finished piece once `tools/game-dev/check.py` passes, with a message that "
                    "says what changed and why; never push without an explicit request.",
}
PREVIEW_TEXT = {
    "in-game": "the user checks results in the running game; do not build screenshot or comparison pages "
               "unless asked.",
    "web-page": "show models, images, videos and UI changes on a local web page: side by side, a before/after "
                "slider, or both, with measured numbers and a short list of what to check (skill `compare-page` "
                "when installed). Once a result is approved, delete its page and the rejected "
                "variants this work created; ask before deleting anything else.",
}
TEST_RANGE_TEXT = {
    "required": "every new or changed system is reachable in the test range",
    "optional": "keep an existing test range current",
    "none": "the project has no test range",
}


def copy_runtime(root, dry, force, force_files, log):
    target = root / "tools" / "game-dev"
    sources = [HERE / n for n in RUNTIME] + sorted((HERE / "prompts").glob("*.md"))
    for src in sources:
        dst = target / src.relative_to(HERE)
        rel = dst.relative_to(root).as_posix()
        if not dst.exists():
            log("add", rel)
        elif filecmp.cmp(src, dst, shallow=False):
            log("keep", rel)
            continue
        elif force or rel in force_files:
            log("update", rel)
        else:
            log("conflict", f"{rel} differs from the kit copy; kept (--force-file {rel} replaces it)")
            continue
        if not dry:
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, dst)


def new_config(args):
    cfg = {"version": 1, "engine": args.engine, "genre": args.genre or "", "phase": args.phase,
           "policies": {"commit": args.commit, "preview": args.preview, "test_range": args.test_range},
           "models": gamedev_config.DEFAULTS["models"],
           "balance": {**gamedev_config.DEFAULTS["balance"], "source": args.balance},
           "commands": {"lint": args.lint_command or "", "test": args.test_command or "", "run": args.run_command or ""},
           "paths": gamedev_config.DEFAULTS["paths"]}
    problems = gamedev_config.validate(gamedev_config.merge(gamedev_config.DEFAULTS, cfg))
    if problems:
        raise SystemExit("install: " + "; ".join(problems))
    return cfg


def write_config(root, args, dry, log):
    path = root / gamedev_config.CONFIG_NAME
    if path.exists():
        log("keep", f"{gamedev_config.CONFIG_NAME} exists; review it instead of rewriting")
        return
    log("add", gamedev_config.CONFIG_NAME)
    if not dry:
        path.write_text(json.dumps(new_config(args), indent=2) + "\n", encoding="utf-8")


def section_text(cfg):
    template = (ASSETS / "agents-section.md").read_text(encoding="utf-8")
    balance = cfg["balance"]
    source = ("JSON checked against schemas in `" + balance["schemas"] + "`" if balance["source"] == "json"
              else "JSON imported from the XLSX workbooks in `" + balance["workbooks"] + "`; edit the workbooks")
    return template.format(engine=cfg["engine"], genre=cfg["genre"] or "unset", phase=cfg["phase"],
                           warn_lines=cfg["code"]["warn_lines"], max_lines=cfg["code"]["max_lines"],
                           data=balance["data"], balance=source, commit=COMMIT_TEXT[cfg["policies"]["commit"]],
                           preview=PREVIEW_TEXT[cfg["policies"]["preview"]],
                           test_range=TEST_RANGE_TEXT[cfg["policies"]["test_range"]])


def write_section(root, cfg, dry, log):
    path = root / "AGENTS.md"
    section = section_text(cfg)
    if not path.exists():
        text, action = f"# {root.name}\n\n{section}", "add"
    else:
        current = path.read_text(encoding="utf-8")
        if SECTION.search(current):
            text = SECTION.sub(lambda _: section, current, count=1)
            action = "keep" if text == current else "update"
        else:
            text, action = current.rstrip("\n") + "\n\n" + section, "update"
    log(action, "AGENTS.md game-dev section")
    if action != "keep" and not dry:
        path.write_text(text, encoding="utf-8")


def write_adapter(root, dry, log):
    path = root / CLAUDE_ADAPTER
    if not path.exists():
        log("add", f"{CLAUDE_ADAPTER} (imports AGENTS.md)")
        if not dry:
            path.write_text("@AGENTS.md\n", encoding="utf-8")
    elif not re.search(r"@(?:\./)?AGENTS\.md", path.read_text(encoding="utf-8")):
        log("conflict", f"{CLAUDE_ADAPTER} does not import AGENTS.md; add the line '@AGENTS.md' or merge by hand")
    else:
        log("keep", CLAUDE_ADAPTER)


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--project", required=True)
    p.add_argument("--engine", choices=gamedev_config.ENGINES, required=True)
    p.add_argument("--genre")
    p.add_argument("--phase", choices=gamedev_config.PHASES, default="pre-alpha")
    p.add_argument("--balance", choices=gamedev_config.BALANCE_SOURCES, default="json")
    p.add_argument("--commit", choices=gamedev_config.COMMIT_POLICIES, default="on-request")
    p.add_argument("--preview", choices=gamedev_config.PREVIEW_POLICIES, default="in-game")
    p.add_argument("--test-range", choices=gamedev_config.TEST_RANGE_POLICIES, default="optional")
    p.add_argument("--lint-command")
    p.add_argument("--test-command")
    p.add_argument("--run-command")
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--force", action="store_true", help="replace every runtime file that differs from the kit")
    p.add_argument("--force-file", action="append", default=[], metavar="PATH",
                   help="replace this one runtime file, e.g. tools/game-dev/pyramid.py (repeatable)")
    args = p.parse_args(argv)
    root = Path(args.project).resolve()
    if not root.is_dir():
        raise SystemExit(f"install: no such project folder: {root}")
    actions = []

    def log(action, what):
        actions.append((action, what))
        print(f"{action:8} {what}")

    known = {f"tools/game-dev/{n}" for n in RUNTIME} | {f"tools/game-dev/prompts/{p.name}" for p in (HERE / "prompts").glob("*.md")}
    for name in sorted(set(args.force_file) - known):
        log("conflict", f"--force-file {name} is not a runtime file; expected one of {', '.join(sorted(known))}")
    copy_runtime(root, args.dry_run, args.force, set(args.force_file), log)
    write_config(root, args, args.dry_run, log)
    existing = root / gamedev_config.CONFIG_NAME
    cfg = (gamedev_config.load(root)[0] if existing.exists()
           else gamedev_config.merge(gamedev_config.DEFAULTS, new_config(args)))
    write_section(root, cfg, args.dry_run, log)
    write_adapter(root, args.dry_run, log)
    if args.dry_run:
        print("dry run: nothing written")
    return 1 if any(a == "conflict" for a, _ in actions) else 0


if __name__ == "__main__":
    sys.exit(main())
