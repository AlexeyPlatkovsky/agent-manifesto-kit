"""Inventory a game project for game-dev-setup. Read-only.

    python3 audit.py --project DIR [--json]

Reports facts only: engine, existing AI instructions and their size, Taskpilot shape, roadmap,
Astro Preview portal, data and balance files, test layout, code size and linter, asset signals,
available CLIs, model names hard-coded in scripts, and the installed game-dev files. `suggest` lists the companion
capabilities whose signals were found; the skill decides with the user what to install.
"""

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import code_size  # noqa: E402
import gamedev_config  # noqa: E402
import instruction_size  # noqa: E402
import pyramid  # noqa: E402

SKIP = {".git", "node_modules", "dist", "build", ".godot", ".venv", "venv", "__pycache__", "local", ".cache"}
CLAUDE_ADAPTER = "CLAUDE" + ".md"
MODEL_NAME = re.compile(r"\b(?:gpt-(?:\d|image-)[\w.-]*|claude-(?:opus|sonnet|haiku|fable|mythos)[\w.-]*|o\d-[\w-]+)\b")
SCRIPT_SUFFIXES = {".py", ".sh", ".mjs", ".js", ".ts", ".toml"}
IMAGE = {".png", ".jpg", ".jpeg", ".webp"}
AUDIO = {".wav", ".ogg", ".mp3", ".flac"}
RUNTIME = ("gamedev_config.py", "delegate.py", "balance.py", "pyramid.py", "instruction_size.py", "code_size.py",
           "check.py", "prompts/code_review.md", "prompts/visual_review.md", "prompts/image.md")
LINTER = re.compile(r"^(?:eslint\.config\.[cm]?[jt]s|\.eslintrc.*|\.?oxlintrc\.jsonc?|oxlint\.config\.m?ts|\.?biome\.jsonc?|\.?gdlintrc)$")
FORMATTER = re.compile(r"^(?:\.prettierrc.*|prettier\.config\..+|\.oxfmtrc.*|oxfmt\.config\.m?ts|\.?biome\.jsonc?|\.?gdformatrc)$")
# Asset signals are read from the paths of images, so they name a likely need, not a certain one.
CONCEPT = re.compile(r"concept|reference|art/direction", re.I)
SHEET = re.compile(r"turn[-_ ]?around|(?:model|character|creature)[-_ ]?sheet|(?:front|side|back)[-_ ]view", re.I)
SPRITE = re.compile(r"sprite|tile[-_ ]?(?:set|sheet)|atlas", re.I)
MACHINES = re.compile(r"mech(?!ani[cs])|vehicle|tank|turret|aircraft|helicopter|drone", re.I)
CHARACTERS = re.compile(r"character|creature|monster|animal|enem(?:y|ies)|npc|hero(?![-_ ]?prop)", re.I)
VOXEL = re.compile(r"voxel", re.I)


def walk(root, limit=20000):
    count = 0
    for folder, dirs, names in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP and not (d.startswith(".") and d not in (".claude", ".agents",
                                                                                              ".codex", ".astro"))]
        for name in names:
            count += 1
            if count > limit:
                return
            yield Path(folder) / name


def runtime_state(root, name):
    """missing, same (as this kit version) or differs (stale or adapted by the project); prompts included."""
    installed = root / "tools/game-dev" / name
    if not installed.is_file():
        return "missing"
    return "same" if installed.read_bytes() == (HERE / name).read_bytes() else "differs"


def engine(root):
    if (root / "project.godot").is_file() or any(root.glob("*/project.godot")) or any(root.glob("*/*/project.godot")):
        return "godot"
    pkg = root / "package.json"
    if pkg.is_file():
        try:
            deps = json.loads(pkg.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            deps = {}
        names = {**deps.get("dependencies", {}), **deps.get("devDependencies", {})}
        if "three" in names:
            return "threejs"
    return "other"


def lines(path):
    return len(path.read_text(encoding="utf-8", errors="replace").splitlines()) if path.is_file() else None


def taskpilot(root):
    items = root / ".taskpilot" / "items"
    if not (root / ".taskpilot" / "project.yaml").is_file():
        return None
    by_type, by_status, orphans, no_dod = {}, {}, 0, 0
    for item in sorted(items.glob("*.yaml")) if items.is_dir() else []:
        text = item.read_text(encoding="utf-8", errors="replace")
        kind = (re.search(r"^type:\s*(\S+)", text, re.M) or [None, "?"])[1]
        status = (re.search(r"^status:\s*(\S+)", text, re.M) or [None, "?"])[1]
        by_type[kind] = by_type.get(kind, 0) + 1
        by_status[status] = by_status.get(status, 0) + 1
        if kind in ("task", "bug") and not re.search(r"^parent_id:\s*\S", text, re.M):
            orphans += 1
        if kind == "feature" and not re.search(r"^dod:", text, re.M):
            no_dod += 1
    return {"types": by_type, "statuses": by_status, "tasks_without_parent": orphans, "features_without_dod": no_dod}


def code_state(root, rel):
    """Linter and formatter configs, and what breaks the code limits (the project's own, or the defaults)."""
    try:
        cfg = gamedev_config.load(root, required=False)[0]
    except gamedev_config.ConfigError:
        cfg = gamedev_config.DEFAULTS
    try:
        baseline = code_size.read_baseline(root / cfg["code"]["baseline_file"])
    except ValueError:
        baseline = None
    problems, warnings, broken = code_size.measure(root, cfg["code"], baseline)
    return {"linter": sorted(r for r in rel if LINTER.match(Path(r).name)),
            "formatter": sorted(r for r in rel if FORMATTER.match(Path(r).name)),
            "lint_command": cfg["commands"]["lint"], "baseline": baseline is not None, "over_limit": broken, "problems": len(problems), "large_files": warnings[:20]}


def audit(root):
    root = Path(root).resolve()
    files = list(walk(root))
    rel = [p.relative_to(root).as_posix() for p in files]
    suffixes = {}
    for p in files:
        suffixes[p.suffix.lower()] = suffixes.get(p.suffix.lower(), 0) + 1
    detected = engine(root)
    hardcoded = []
    managed = instruction_size.kit_managed(root)
    for p, r in zip(files, rel):
        own = r.startswith(("tools/game-dev/", ".claude/skills/game-", ".agents/skills/game-")) or p.resolve() in managed
        if p.suffix in SCRIPT_SUFFIXES and not own and p.stat().st_size < 200_000:
            found = sorted(set(MODEL_NAME.findall(p.read_text(encoding="utf-8", errors="replace"))))
            if found:
                hardcoded.append({"file": r, "models": found})
    preset = gamedev_config.TEST_PRESETS[detected]
    counts, test_problems = pyramid.measure(root, preset) if preset["levels"] else ({}, [])
    images = [r for r in rel if Path(r).suffix.lower() in IMAGE and not SPRITE.search(r)]
    concepts = [r for r in images if CONCEPT.search(r)]
    sheets = [r for r in images if SHEET.search(r)]
    concept_dirs = sorted({str(Path(r).parent) for r in concepts})
    git = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True,
                         stdin=subprocess.DEVNULL)
    report = {
        "root": str(root),
        "git": {"repo": git.returncode == 0, "uncommitted": git.stdout.splitlines()[:40] if git.returncode == 0 else []},
        "engine": detected,
        "game_dev": {
            "config": (root / gamedev_config.CONFIG_NAME).is_file(),
            "web_preview": web_preview(root),
            "runtime": {name: runtime_state(root, name) for name in RUNTIME},
            "agents_section": "<!-- game-dev:begin" in ((root / "AGENTS.md").read_text(encoding="utf-8")
                                                        if (root / "AGENTS.md").is_file() else ""),
        },
        "instructions": {
            "AGENTS.md": lines(root / "AGENTS.md"),
            CLAUDE_ADAPTER: lines(root / CLAUDE_ADAPTER),
            "claude_imports_agents": bool(re.search(r"@(?:\./)?AGENTS\.md", (root / CLAUDE_ADAPTER).read_text(
                encoding="utf-8") if (root / CLAUDE_ADAPTER).is_file() else "")),
            "skills": sorted({p.parent.name for p in files if p.name == "SKILL.md"}),
            "agents": sorted(r for r in rel if re.match(r"\.(claude/agents/.+\.md|codex/agents/.+\.toml)$", r)),
            "hooks": sorted(r for r in rel if r.startswith((".githooks/", "scripts/hooks/"))),
        },
        "taskpilot": taskpilot(root),
        "roadmap": {"plan": (root / "docs/roadmap_plan.json").is_file(), "page": (root / "docs/roadmap.html").is_file(),
                    "phase_docs": sorted(r for r in rel if re.search(r"(pre-alpha|alpha|beta)[^/]*\.md$", r))},
        "astro": {"portal": (root / ".astro/portal.json").is_file(), "wiki_pages": len(list(root.glob("docs/wiki/*.md"))),
                  "readme": (root / "README.md").is_file()},
        "data": {
            "json": sorted(r for r in rel if r.endswith(".json") and not r.endswith(".schema.json")
                           and re.search(r"(?:^|/)(?:data|balance)/", r))[:40],
            "json_in_code": len([r for r in rel if r.endswith(".json") and re.match(r"(?:src|game|scripts)/", r)
                                 and not re.search(r"(?:^|/)(?:data|balance)/", r)]),
            "xlsx": sorted(r for r in rel if r.endswith(".xlsx"))[:40],
            "schemas": sorted(r for r in rel if r.endswith(".schema.json"))[:40],
        },
        "tests": {"preset": detected, "counts": counts, "problems": test_problems[:20]},
        "code": code_state(root, rel),
        "assets": {"blend": suffixes.get(".blend", 0), "fbx_glb": suffixes.get(".fbx", 0) + suffixes.get(".glb", 0),
                   "audio": sum(suffixes.get(s, 0) for s in AUDIO), "concept_dirs": concept_dirs[:20],
                   "characters": sorted({r for r in concepts if CHARACTERS.search(r)} | {r for r in sheets if not MACHINES.search(r)})[:20],
                   "machines": sorted(r for r in {*concepts, *sheets} if MACHINES.search(r))[:20]},
        "clis": {name: shutil.which(name) is not None
                 for name in ("codex", "claude", "taskpilot", "blender", "godot", "node", "agentkit")},
        "hardcoded_models": hardcoded[:30],
    }
    report["suggest"] = suggest(report)
    return report


def web_preview(root):
    try:
        policies = json.loads((root / gamedev_config.CONFIG_NAME).read_text(encoding="utf-8")).get("policies", {})
    except (OSError, ValueError, AttributeError):
        return False
    return isinstance(policies, dict) and policies.get("preview") == "web-page"


def suggest(r):
    """Companion capabilities whose signals were found, with the signal; the user decides.

    roadmap, astro-preview and self-reflection are always offered: every game gets phases, a portal
    entry with wiki and README, and retros.
    """
    out = [{"name": "roadmap", "kind": "skill", "why": "always offered: phases and milestones from Taskpilot"}]
    out.append({"name": "astro-preview", "kind": "skill", "why": "always offered: portal entry, wiki and README"})
    a = r["assets"]
    if a["blend"] or a["fbx_glb"] or r["clis"]["blender"]:
        out.append({"name": "blender-3d", "kind": "bundle", "why": f"{a['blend']} .blend, {a['fbx_glb']} fbx/glb files"})
    if a["concept_dirs"]:
        why = f"concept images in {', '.join(a['concept_dirs'][:3])}"
        out += [{"name": n, "kind": "skill", "why": why + note} for n, note in (
            ("art-direction-pass", ""), ("concept-scene-builder", ""), ("blender-hero-prop", ": single props and building parts"))]
    if a["machines"]:
        out.append({"name": "blender-machine", "kind": "skill", "why": f"machine images, e.g. {a['machines'][0]}"})
    voxel = [c for c in a["characters"] if VOXEL.search(c)]
    smooth = [c for c in a["characters"] if c not in voxel]
    if smooth:
        out.append({"name": "blender-model-from-sheet", "kind": "skill", "why": f"character or creature images, e.g. {smooth[0]}"})
    if voxel:
        out.append({"name": "blender-voxel-character", "kind": "skill", "why": f"voxel characters, e.g. {voxel[0]}"})
    if r["clis"]["codex"] != r["clis"]["claude"]:
        out.append({"name": "code-reviewer", "kind": "agent",
                    "why": "only one agent CLI found: a fresh-context review in the same tool"})
    if a["fbx_glb"]:
        out.append({"name": "mixamo", "kind": "skill", "why": "humanoid models may need a rig and clips; part of the bundle assets"})
    if r["game_dev"]["web_preview"]:
        out.append({"name": "compare-page", "kind": "skill", "why": "policies.preview is web-page"})
    needs = [f"{a['audio']} audio files" if a["audio"] else "no audio files yet" if r["engine"] != "other" else "",
             f"{a['fbx_glb']} fbx/glb files" if a["fbx_glb"] else ""]
    if any(needs):
        out.append({"name": "assets", "kind": "bundle", "why": "free sounds, 3D assets and animations, local music: "
                    + ", ".join(n for n in needs if n)})
    if a["audio"]:
        out.append({"name": "sfx-creator", "kind": "skill",
                    "why": f"{a['audio']} audio files; made with a local sfx-factory, part of the bundle assets"})
    if r["engine"] == "threejs":
        out.append({"name": "qa-automation", "kind": "bundle", "why": "browser game: Playwright e2e"})
    out.append({"name": "self-reflection", "kind": "skill", "why": "always offered: retro after a session, then fix skills"})
    return out


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--project", default=".")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    report = audit(args.project)
    if args.json:
        print(json.dumps(report, indent=1))
    else:
        for key, value in report.items():
            print(f"{key}: {json.dumps(value, ensure_ascii=False)[:300]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
