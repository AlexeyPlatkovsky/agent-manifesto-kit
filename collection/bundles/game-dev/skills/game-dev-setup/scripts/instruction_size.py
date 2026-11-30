"""Keep AI instructions lean.

    python3 tools/game-dev/instruction_size.py [--project DIR]

Limits come from game-dev.json `limits`: every file in `instruction_files` stays within
`max_lines`; every project skill (`.claude/skills/*/SKILL.md`, `.agents/skills/*/SKILL.md`)
stays within `skill_max_chars`; every skill and agent `description` stays within
`description_max_chars`. Skills and agents that `agentkit sync` manages (listed in an
`.agentkit-lock.json` in the project root or above it, up to the git root) are skipped: the kit keeps them within limits, and a local edit would break
sync. Turn a rule into a script check instead of growing these files.
"""

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gamedev_config  # noqa: E402

DESCRIPTION = re.compile(r"^description:\s*(.+?)\s*$", re.M)
SKILL_GLOBS = (".claude/skills/*/SKILL.md", ".agents/skills/*/SKILL.md")
AGENT_GLOBS = (".claude/agents/*.md",)


def description(text):
    if not text.startswith("---"):
        return None
    head = text.split("\n---", 1)[0]
    match = DESCRIPTION.search(head)
    return match.group(1).strip("'\"") if match else None


def kit_managed(root):
    """Absolute paths that agentkit sync manages.

    A lock lists paths relative to its own folder. Locks are read from the project root up to the
    enclosing git repository root, so a game in a subfolder of a synced repository is covered too.
    """
    managed = set()
    root = Path(root).resolve()
    for folder in (root, *root.parents):
        try:
            files = json.loads((folder / ".agentkit-lock.json").read_text(encoding="utf-8")).get("files")
        except (OSError, ValueError, AttributeError):
            files = None
        if isinstance(files, dict):
            managed |= {(folder / rel).resolve() for rel in files}
        if (folder / ".git").exists():
            break
    return managed


def measure(root, limits, skipped=None):
    problems = []
    managed = kit_managed(root)
    for name in limits["instruction_files"]:
        path = root / name
        if path.is_file():
            lines = len(path.read_text(encoding="utf-8").splitlines())
            if lines > limits["max_lines"]:
                problems.append(f"{name}: {lines} lines > {limits['max_lines']}; move detail into a skill or a script")
    seen = set()
    for pattern in SKILL_GLOBS + AGENT_GLOBS:
        for path in sorted(root.glob(pattern)):
            real = path.resolve()
            if real in seen:
                continue
            seen.add(real)
            text = path.read_text(encoding="utf-8")
            rel = path.relative_to(root).as_posix()
            if real in managed:
                if skipped is not None:
                    skipped.append(rel)
                continue
            if path.name == "SKILL.md" and len(text) > limits["skill_max_chars"]:
                problems.append(f"{rel}: {len(text)} chars > {limits['skill_max_chars']}; split it or move "
                                "reference detail into references/")
            desc = description(text)
            if desc and len(desc) > limits["description_max_chars"]:
                problems.append(f"{rel}: description {len(desc)} chars > {limits['description_max_chars']}")
    return problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project")
    args = parser.parse_args(argv)
    try:
        cfg, root = gamedev_config.load(args.project)
    except gamedev_config.ConfigError as error:
        print(f"instruction_size: {error}", file=sys.stderr)
        return 2
    skipped = []
    problems = measure(root, cfg["limits"], skipped)
    for line in problems:
        print(line)
    print(f"instruction_size: {len(problems)} problem(s); {len(skipped)} kit-managed file(s) skipped")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
