"""Load and validate a project's game-dev.json (shared by every tools/game-dev script).

The file lives at the project root. Missing keys fall back to DEFAULTS, so a project only
records what it changed. Standard library only.
"""

import copy
import json
from pathlib import Path

CONFIG_NAME = "game-dev.json"
ENGINES = ("godot", "threejs", "other")
PHASES = ("pre-alpha", "alpha", "beta", "release")
COMMIT_POLICIES = ("on-request", "after-checks")
PREVIEW_POLICIES = ("in-game", "web-page")
TEST_RANGE_POLICIES = ("required", "optional", "none")
BALANCE_SOURCES = ("json", "xlsx")
TOOLS = ("codex", "claude")
ROLES = ("image", "code_review", "visual_review", "claude_review")

# Test levels ordered from the base of the pyramid to its tip. `pattern` matches a path
# relative to the project root (forward slashes); `case` counts test declarations.
TEST_PRESETS = {
    "threejs": {
        "case": r"^\s*(?:it|test)(?:\.(?:each|for|concurrent|fails|runIf|skipIf)(?:\([^)]*\))?)*\s*\(",
        "levels": [
            {"name": "unit", "pattern": r"^src/.+\.unit\.test\.tsx?$"},
            {"name": "component", "pattern": r"^src/.+\.comp\.test\.tsx?$"},
            {"name": "integration", "pattern": r"^tests/integration/.+\.int\.test\.tsx?$"},
            {"name": "e2e", "pattern": r"^tests/e2e/.+\.spec\.tsx?$"},
        ],
        "any_test": r"\.(?:test|spec)\.[cm]?[jt]sx?$",
        "forbidden": r"\b(?:it|test|describe)(?:\.\w+)*\.only\b|\b(?:it|test|describe)(?:\.\w+)*\.(?:skip|fixme)\s*\(\s*['\"`]",
    },
    "godot": {
        "case": r"^func\s+test_\w*\s*\(",
        "levels": [
            {"name": "unit", "pattern": r"(?:^|/)tests/unit/.+\.gd$"},
            {"name": "component", "pattern": r"(?:^|/)tests/component/.+\.gd$"},
            {"name": "integration", "pattern": r"(?:^|/)tests/integration/.+\.gd$"},
            {"name": "e2e", "pattern": r"(?:^|/)tests/e2e/.+\.gd$"},
        ],
        "any_test": r"(?:^|/)(?:test_\w+|\w+_(?:test|smoke))\.gd$",  # a Godot project may sit in a subfolder
        "forbidden": r"^\s*#\s*(?:SKIP|ONLY)\b",
    },
}
TEST_PRESETS["other"] = {"case": "", "levels": [], "any_test": "", "forbidden": ""}

DEFAULTS = {
    "version": 1,
    "engine": "other",
    "genre": "",
    "phase": "pre-alpha",
    "policies": {"commit": "on-request", "preview": "in-game", "test_range": "optional"},
    # Defaults only: the project owns these values and changes them here, never in scripts.
    "models": {
        "image": {"tool": "codex", "model": "gpt-6.2-sol", "effort": "high"},
        "code_review": {"tool": "codex", "model": "gpt-6.2-sol", "effort": "high"},
        "visual_review": {"tool": "codex", "model": "gpt-6.2-sol", "effort": "high"},
        "claude_review": {"tool": "claude", "model": "claude-sonnet-5-5", "effort": "high"},
    },
    "balance": {"source": "json", "data": "data", "schemas": "data/schemas", "workbooks": "design/balance"},
    "tests": None,  # None means the engine preset
    "limits": {"instruction_files": ["AGENTS.md"], "max_lines": 80, "skill_max_chars": 10000,
               "description_max_chars": 400},
    "code": {"suffixes": [".ts", ".tsx", ".js", ".jsx", ".mjs", ".cjs", ".mts", ".cts", ".css", ".gd", ".gdshader",
                          ".gdshaderinc", ".glsl", ".vert", ".frag", ".wgsl", ".cs", ".py"],
             "exclude": ["addons/*", "*/addons/*"], "warn_lines": 400, "max_lines": 600, "max_line_length": 140, "comment_lines": 2,
             "doc_lines": 5, "baseline_file": "code-size-baseline.json"},
    # Shell commands; check.py runs `lint`, then `test`, after the game-dev checks.
    "commands": {"lint": "", "test": "", "run": ""},
    "paths": {"generated_art": "assets/generated", "sfx_factory": None},
    "timeouts": {"delegate_seconds": 1800},
}


class ConfigError(ValueError):
    pass


def merge(base, override):
    out = copy.deepcopy(base)
    for key, value in (override or {}).items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = merge(out[key], value)
        else:
            out[key] = copy.deepcopy(value)
    return out


def find_root(start=None):
    """The nearest folder at or above `start` that holds game-dev.json, else `start`."""
    here = Path(start or Path.cwd()).resolve()
    for folder in (here, *here.parents):
        if (folder / CONFIG_NAME).is_file():
            return folder
    return here


SECTIONS = ("policies", "models", "balance", "code", "commands", "limits", "paths", "timeouts")
CODE_NUMBERS = ("warn_lines", "max_lines", "max_line_length", "comment_lines", "doc_lines")


def validate(cfg):
    wrong = [key for key in SECTIONS if not isinstance(cfg.get(key), dict)]
    if wrong:
        return [f"{key} must be an object" for key in wrong]
    wrong = [f"models.{role}" for role, spec in cfg["models"].items() if not isinstance(spec, dict)]
    if wrong:
        return [f"{key} must be an object with tool, model and effort" for key in wrong]
    problems = []

    def one_of(path, value, allowed):
        if value not in allowed:
            problems.append(f"{path} is {value!r}; expected one of {', '.join(allowed)}")

    one_of("engine", cfg.get("engine"), ENGINES)
    one_of("phase", cfg.get("phase"), PHASES)
    policies = cfg.get("policies") or {}
    one_of("policies.commit", policies.get("commit"), COMMIT_POLICIES)
    one_of("policies.preview", policies.get("preview"), PREVIEW_POLICIES)
    one_of("policies.test_range", policies.get("test_range"), TEST_RANGE_POLICIES)
    one_of("balance.source", (cfg.get("balance") or {}).get("source"), BALANCE_SOURCES)
    for role in ROLES:
        spec = (cfg.get("models") or {}).get(role)
        if not isinstance(spec, dict):
            problems.append(f"models.{role} is missing")
            continue
        one_of(f"models.{role}.tool", spec.get("tool"), TOOLS)
        for key in ("model", "effort"):
            if not isinstance(spec.get(key), str) or not spec[key].strip():
                problems.append(f"models.{role}.{key} must be a non-empty string")
    if not isinstance(cfg["paths"].get("generated_art"), str) or not cfg["paths"]["generated_art"].strip():
        problems.append("paths.generated_art must be a non-empty string")
    seconds = cfg["timeouts"].get("delegate_seconds")
    if not isinstance(seconds, int) or isinstance(seconds, bool) or seconds <= 0:
        problems.append("timeouts.delegate_seconds must be a positive integer")
    if (cfg.get("models") or {}).get("image", {}).get("tool") == "claude":
        problems.append("models.image.tool must be codex: image generation runs in Codex")
    code = cfg["code"]
    for key in CODE_NUMBERS:
        if type(code.get(key)) is not int or code[key] <= 0:
            problems.append(f"code.{key} must be a positive integer")
    for key in ("suffixes", "exclude"):
        if not isinstance(code.get(key), list) or not all(isinstance(v, str) for v in code[key]):
            problems.append(f"code.{key} must be a list of strings")
    if not isinstance(code.get("baseline_file"), str) or not code["baseline_file"].strip():
        problems.append("code.baseline_file must be a non-empty string")
    if not isinstance(cfg["commands"].get("lint"), str):
        problems.append("commands.lint must be a string")
    tests = cfg.get("tests")
    if tests is not None:
        if not isinstance(tests, dict) or not isinstance(tests.get("levels"), list):
            problems.append("tests must be null or an object with a levels list")
        else:
            for i, level in enumerate(tests["levels"]):
                if not isinstance(level, dict) or not level.get("name") or not level.get("pattern"):
                    problems.append(f"tests.levels[{i}] needs name and pattern")
    return problems


def load(root=None, required=True):
    """Return (config, root). Raises ConfigError on a missing (when required) or invalid file."""
    root = find_root(root)
    path = root / CONFIG_NAME
    raw = {}
    if path.is_file():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            raise ConfigError(f"{path}: invalid JSON: {error}") from error
        if not isinstance(raw, dict):
            raise ConfigError(f"{path}: top level must be an object")
    elif required:
        raise ConfigError(f"{path} not found: run the game-dev-setup skill first")
    cfg = merge(DEFAULTS, raw)
    if cfg.get("tests") is None:
        cfg["tests"] = copy.deepcopy(TEST_PRESETS.get(cfg.get("engine"), TEST_PRESETS["other"]))
    problems = validate(cfg)
    if problems:
        raise ConfigError(f"{path}: " + "; ".join(problems))
    return cfg, root
