"""Check that the project's tests form a pyramid.

    python3 tools/game-dev/pyramid.py [--project DIR] [--json]

Levels come from game-dev.json `tests` (default: the engine preset). Fails when a test file
matches no level, a file holds a focused or skipped test (`forbidden`), or a higher level has
more test declarations than the level below it. The shape is judged only from 12 declarations
on, because a pyramid needs something to be built from.
"""

import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gamedev_config  # noqa: E402

SKIP_DIRS = {".git", "node_modules", "dist", "build", ".godot", ".venv", "addons", "local"}
MIN_TOTAL_FOR_SHAPE = 12


def files(root):
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP_DIRS and not d.startswith(".")]
        for name in names:
            yield (Path(folder) / name).relative_to(root).as_posix()


def measure(root, tests):
    levels = [(lvl["name"], re.compile(lvl["pattern"])) for lvl in tests.get("levels", [])]
    any_test = re.compile(tests["any_test"]) if tests.get("any_test") else None
    case = re.compile(tests["case"], re.M) if tests.get("case") else None
    forbidden = re.compile(tests["forbidden"], re.M) if tests.get("forbidden") else None
    counts = {name: {"files": 0, "cases": 0} for name, _ in levels}
    problems = []
    for path in files(root):
        level = next((name for name, rx in levels if rx.search(path)), None)
        if level is None:
            if any_test and any_test.search(path):
                problems.append(f"{path}: matches no test level ({', '.join(n for n, _ in levels)})")
            continue
        source = (root / path).read_text(encoding="utf-8", errors="replace")
        if forbidden and forbidden.search(source):
            problems.append(f"{path}: holds a focused or skipped test; fix it or remove it")
        counts[level]["files"] += 1
        counts[level]["cases"] += len(case.findall(source)) if case else 0
    total = sum(c["cases"] for c in counts.values())
    names = [n for n, _ in levels]
    if total >= MIN_TOTAL_FOR_SHAPE:
        for lower, upper in zip(names, names[1:]):
            if counts[upper]["cases"] > counts[lower]["cases"]:
                problems.append(f"pyramid inverted: {counts[upper]['cases']} {upper} but only "
                                f"{counts[lower]['cases']} {lower}; move coverage down a level or add {lower} tests")
    return counts, problems


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        cfg, root = gamedev_config.load(args.project)
    except gamedev_config.ConfigError as error:
        print(f"pyramid: {error}", file=sys.stderr)
        return 2
    if not cfg["tests"].get("levels"):
        print("pyramid: no test levels configured (engine 'other'); set tests.levels in game-dev.json")
        return 0
    counts, problems = measure(root, cfg["tests"])
    if args.json:
        print(json.dumps({"counts": counts, "problems": problems}, indent=1))
    else:
        for line in problems:
            print(line)
        print("test declarations: " + ", ".join(f"{n} {c['cases']}" for n, c in counts.items()))
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
