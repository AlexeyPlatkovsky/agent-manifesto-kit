"""Run every game-dev check, then the project's own tests.

    python3 tools/game-dev/check.py [--project DIR] [--skip-tests]

Order: game-dev.json validity, instruction size, test pyramid, balance data (schemas, and XLSX
drift when balance.source is xlsx), then `commands.test` from game-dev.json. Prints one line per
step and exits non-zero when any step fails. Report what it printed, not what you expected.
"""

import argparse
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import gamedev_config  # noqa: E402


def step(name, command, root, shell=False):
    result = subprocess.run(command, cwd=root, capture_output=True, text=True, stdin=subprocess.DEVNULL, shell=shell)
    output = (result.stdout + result.stderr).strip()
    status = "pass" if result.returncode == 0 else "FAIL"
    print(f"[{status}] {name}")
    if result.returncode:
        print("\n".join("    " + line for line in output.splitlines()[-30:]))
    return result.returncode == 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project")
    parser.add_argument("--skip-tests", action="store_true", help="only the game-dev checks")
    args = parser.parse_args(argv)
    try:
        cfg, root = gamedev_config.load(args.project)
    except gamedev_config.ConfigError as error:
        print(f"[FAIL] game-dev.json: {error}")
        return 1
    print("[pass] game-dev.json")
    py = sys.executable
    ok = step("instruction size", [py, str(HERE / "instruction_size.py"), "--project", str(root)], root)
    ok &= step("test pyramid", [py, str(HERE / "pyramid.py"), "--project", str(root)], root)
    ok &= step("balance data", [py, str(HERE / "balance.py"), "--project", str(root), "check"], root)
    if cfg["balance"]["source"] == "xlsx":
        if (root / cfg["balance"]["workbooks"]).is_dir():
            ok &= step("balance workbooks", [py, str(HERE / "balance.py"), "--project", str(root), "import",
                                             "--check"], root)
        else:
            print(f"[skip] balance workbooks: no {cfg['balance']['workbooks']} folder yet")
    test_command = cfg["commands"].get("test")
    if args.skip_tests:
        print("[skip] project tests (--skip-tests)")
    elif test_command:
        ok &= step(f"project tests: {test_command}", test_command, root, shell=True)
    else:
        print("[skip] project tests: commands.test is empty in game-dev.json")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
