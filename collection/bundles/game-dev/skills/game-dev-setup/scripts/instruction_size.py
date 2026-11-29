"""Keep AI instructions lean.

    python3 tools/game-dev/instruction_size.py [--project DIR]

Limits come from game-dev.json `limits`: every file in `instruction_files` stays within
`max_lines`; every project skill (`.claude/skills/*/SKILL.md`, `.agents/skills/*/SKILL.md`)
stays within `skill_max_chars`; every skill and agent `description` stays within
`description_max_chars`. Turn a rule into a script check instead of growing these files.
"""

import argparse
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


def measure(root, limits):
    problems = []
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
    problems = measure(root, cfg["limits"])
    for line in problems:
        print(line)
    print(f"instruction_size: {len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
