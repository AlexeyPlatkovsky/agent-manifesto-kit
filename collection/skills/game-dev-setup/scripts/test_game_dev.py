"""Tests for the game-dev runtime. Standard library only; no model, network or Codex call.

    python3 -m unittest discover -s <skill>/scripts
"""

import contextlib
import io
import json
import os
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import audit  # noqa: E402
import balance  # noqa: E402
import check  # noqa: E402
import code_size  # noqa: E402
import delegate  # noqa: E402
import gamedev_config  # noqa: E402
import install  # noqa: E402
import instruction_size  # noqa: E402
import pyramid  # noqa: E402


def quiet(fn, *args, **kwargs):
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
        code = fn(*args, **kwargs)
    return code, out.getvalue()


class Project(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, rel, text):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
        return path

    def config(self, **values):
        self.write("game-dev.json", json.dumps(values))


class ConfigTests(Project):
    def test_defaults_fill_missing_keys_and_engine_preset(self):
        self.config(engine="godot")
        cfg, root = gamedev_config.load(self.root)
        self.assertEqual(root, self.root.resolve())
        self.assertEqual(cfg["models"]["code_review"]["tool"], "codex")
        self.assertEqual(cfg["tests"]["levels"][0]["name"], "unit")
        self.assertIn(".gd", cfg["tests"]["levels"][0]["pattern"])

    def test_invalid_values_are_reported(self):
        self.config(engine="unity", models={"image": {"tool": "claude", "model": "x", "effort": "high"}})
        with self.assertRaises(gamedev_config.ConfigError) as error:
            gamedev_config.load(self.root)
        self.assertIn("engine", str(error.exception))
        self.assertIn("image generation runs in Codex", str(error.exception))

    def test_wrong_section_types_are_reported_not_raised(self):
        for bad in ({"models": {"image": "codex"}}, {"policies": "strict"}):
            self.write("game-dev.json", json.dumps(bad))
            with self.assertRaises(gamedev_config.ConfigError) as error:
                gamedev_config.load(self.root)
            self.assertIn("must be an object", str(error.exception))

    def test_null_art_path_and_bad_timeout_are_reported(self):
        self.config(paths={"generated_art": None}, timeouts={"delegate_seconds": "x"})
        with self.assertRaises(gamedev_config.ConfigError) as error:
            gamedev_config.load(self.root)
        self.assertIn("paths.generated_art", str(error.exception))
        self.assertIn("timeouts.delegate_seconds", str(error.exception))

    def test_missing_file_is_an_error_when_required(self):
        with self.assertRaises(gamedev_config.ConfigError):
            gamedev_config.load(self.root)


class DelegateTests(Project):
    def cfg(self):
        self.config(engine="threejs")
        return gamedev_config.load(self.root)[0]

    def test_review_runs_in_the_other_agent(self):
        cfg, found = self.cfg(), (lambda name: f"/bin/{name}")
        self.assertEqual(delegate.review_spec(cfg, "code", "auto", {"CLAUDECODE": "1"}, found)["tool"], "codex")
        self.assertEqual(delegate.review_spec(cfg, "code", "auto", {"CODEX_THREAD_ID": "t"}, found)["tool"], "claude")
        with self.assertRaises(delegate.DelegationError):
            delegate.review_spec(cfg, "code", "codex", {"CODEX_THREAD_ID": "t"}, found)

    def test_missing_cli_fails_closed(self):
        with self.assertRaises(delegate.DelegationError):
            delegate.review_spec(self.cfg(), "visual", "auto", {"CLAUDECODE": "1"}, lambda name: None)

    def test_windows_npm_shim_runs_its_node_target(self):
        bin_dir = self.root / "npm"
        target = bin_dir / "node_modules/@openai/codex/bin/codex.js"
        target.parent.mkdir(parents=True)
        target.write_text("")
        (bin_dir / "node.exe").write_text("")
        shim = bin_dir / "codex.cmd"
        # The template @npmcli/cmd-shim writes for a Node bin.
        shim.write_text("\r\n".join([
            "@ECHO off", "GOTO start", ":find_dp0", "SET dp0=%~dp0", "EXIT /b", ":start", "SETLOCAL",
            "CALL :find_dp0", "", 'IF EXIST "%dp0%\\node.exe" (', '  SET "_prog=%dp0%\\node.exe"', ") ELSE (",
            '  SET "_prog=node"', "  SET PATHEXT=%PATHEXT:;.JS;=;%", ")", "",
            'endLocal & goto #_undefined_# 2>NUL || title %COMSPEC% & "%_prog%"  '
            '"%dp0%\\node_modules\\@openai\\codex\\bin\\codex.js" %*', ""]))
        argv = delegate.executable("codex", which=lambda name: str(shim), os_name="nt")
        self.assertEqual(argv, [str(bin_dir / "node.exe"), str(target)])
        self.assertEqual(delegate.executable("codex", which=lambda name: "/usr/bin/codex", os_name="posix"),
                         ["/usr/bin/codex"])
        shim.write_text("@ECHO off\r\ncmd /c something %*\r\n")
        with self.assertRaises(delegate.DelegationError):
            delegate.executable("codex", which=lambda name: str(shim), os_name="nt")

    def test_review_dry_run_needs_no_reviewer_cli(self):
        self.cfg()
        brief = self.write("brief.md", "Judge the change.")
        with mock.patch.object(delegate.shutil, "which", lambda name: None):
            code, out = quiet(delegate.main, ["--project", str(self.root), "review", "code", "--brief", str(brief),
                                              "--dry-run"], env={"CLAUDECODE": "1"})
            self.assertEqual(code, 0)
            self.assertIn("codex exec", out)
            code, _ = quiet(delegate.main, ["--project", str(self.root), "review", "code", "--brief", str(brief)],
                            env={"CLAUDECODE": "1"})
            self.assertEqual(code, 2)

    def test_timeout_names_the_cli_not_its_interpreter(self):
        with self.assertRaises(delegate.DelegationError) as error:
            delegate.run([sys.executable, "-c", "import time; time.sleep(5)"], "", dict(os.environ), self.root,
                         0.2, "codex")
        self.assertIn("codex did not finish", str(error.exception))

    def test_codex_command_reads_stdin_and_uses_config(self):
        cfg = self.cfg()
        command = delegate.codex_command(self.root, cfg["models"]["code_review"], Path("o.md"), [], "read-only")
        self.assertEqual(command[-1], "-")
        self.assertTrue(command[0].endswith("codex") or command[0].endswith("node.exe") or "codex" in command[1])
        for flag in ("--skip-git-repo-check", "--ephemeral", "--sandbox", "read-only", "gpt-6.2-sol"):
            self.assertIn(flag, command)
        self.assertIn('model_reasoning_effort="high"', command)

    def test_codex_never_asks_for_a_way_out_of_the_sandbox(self):
        self.cfg()
        brief = self.write("brief.md", "Judge the change.")
        prompt = self.write("p.md", "a crate")
        for argv in (["review", "code", "--brief", str(brief)],
                     ["image", "--out", str(self.root / "assets/generated/y.png"), "--prompt", str(prompt)]):
            code, out = quiet(delegate.main, ["--project", str(self.root), *argv, "--dry-run"], env={"CLAUDECODE": "1"})
            self.assertEqual(code, 0)
            self.assertIn('approval_policy="never"', out)

    def test_configured_effort_is_not_overridden_by_the_environment(self):
        self.assertNotIn("CLAUDE_CODE_EFFORT_LEVEL", delegate.child_env({"CLAUDE_CODE_EFFORT_LEVEL": "low"}, "claude"))

    def test_image_refuses_paths_outside_generated_art_and_overwrites(self):
        self.cfg()
        prompt = self.write("p.md", "a crate")
        code, _ = quiet(delegate.main, ["--project", str(self.root), "image", "--out", str(self.root / "x.png"),
                                        "--prompt", str(prompt), "--dry-run"], env={})
        self.assertEqual(code, 2)
        self.write("assets/generated/x.png", "old")
        code, _ = quiet(delegate.main, ["--project", str(self.root), "image", "--out",
                                        str(self.root / "assets/generated/x.png"), "--prompt", str(prompt),
                                        "--dry-run"], env={})
        self.assertEqual(code, 2)
        code, out = quiet(delegate.main, ["--project", str(self.root), "image", "--out",
                                          str(self.root / "assets/generated/y.png"), "--prompt", str(prompt),
                                          "--dry-run"], env={})
        self.assertEqual(code, 0)
        self.assertIn("workspace-write", out)
        self.config(engine="threejs", paths={"generated_art": "../outside"})
        code, _ = quiet(delegate.main, ["--project", str(self.root), "image", "--out",
                                        str(self.root.parent / "outside/x.png"), "--prompt", str(prompt),
                                        "--dry-run"], env={})
        self.assertEqual(code, 2)

    def test_changed_files_sees_edits_to_already_dirty_files(self):
        import shutil
        import subprocess
        if shutil.which("git") is None:
            self.skipTest("git not installed")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.write("package.json", "{}")
        before = delegate.changed_files(self.root)
        self.write("package.json", "{\"x\": 1}")
        after = delegate.changed_files(self.root)
        self.assertNotEqual(before["package.json"], after["package.json"])

    def test_review_prompt_carries_role_rubric_and_attachments(self):
        brief = "Changed the spawner."
        text = delegate.review_prompt("code", self.root, brief, [self.root / "d.patch"])
        self.assertIn("independent reviewer", text)
        self.assertIn("d.patch", text)
        self.assertIn(brief, text)


class BalanceTests(Project):
    def test_schema_subset(self):
        schema = {"type": "array", "uniqueKey": "id", "items": {"type": "object", "required": ["id", "hp"],
                  "additionalProperties": False, "properties": {"id": {"type": "string"},
                                                                "hp": {"type": "integer", "minimum": 1}}}}
        good = [{"id": "a", "hp": 3}]
        bad = [{"id": "a", "hp": 0}, {"id": "a", "hp": 2, "x": 1}, {"hp": 1.5}]
        self.assertEqual(balance.validate(good, schema), [])
        problems = "\n".join(balance.validate(bad, schema))
        for expected in ("minimum", "unknown key", "missing required key 'id'", "expected integer", "duplicate id"):
            self.assertIn(expected, problems)

    def test_check_requires_a_schema_per_data_file(self):
        self.config(engine="other")
        self.write("data/units.json", json.dumps([{"id": "a"}]))
        code, out = quiet(balance.main, ["--project", str(self.root), "check"])
        self.assertEqual(code, 1)
        self.assertIn("no schema", out)
        self.write("data/schemas/units.schema.json", json.dumps({"type": "array", "uniqueKey": "id"}))
        code, out = quiet(balance.main, ["--project", str(self.root), "check"])
        self.assertEqual(code, 0, out)

    def test_xlsx_import_and_drift(self):
        try:
            from openpyxl import Workbook
        except ImportError:
            self.skipTest("openpyxl not installed")
        self.config(engine="other", balance={"source": "xlsx"})
        book = Workbook()
        sheet = book.active
        sheet.title = "units"
        for row in (["id", "hp"], ["unique id", "1..100"], ["scout", 10], ["tank", 40]):
            sheet.append(row)
        book.create_sheet("_notes").append(["ignored"])
        (self.root / "design/balance").mkdir(parents=True)
        book.save(self.root / "design/balance/units.xlsx")
        code, _ = quiet(balance.main, ["--project", str(self.root), "import", "--check"])
        self.assertEqual(code, 1)  # no JSON yet
        code, _ = quiet(balance.main, ["--project", str(self.root), "import"])
        self.assertEqual(code, 0)
        data = json.loads((self.root / "data/units.json").read_text())
        self.assertEqual(data, {"units": [{"id": "scout", "hp": 10}, {"id": "tank", "hp": 40}]})
        code, _ = quiet(balance.main, ["--project", str(self.root), "import", "--check"])
        self.assertEqual(code, 0)
        code, out = quiet(balance.main, ["--project", str(self.root), "check"])
        self.assertEqual(code, 0, out)  # workbook JSON needs no schema
        sheet["B3"] = 11
        book.save(self.root / "design/balance/units.xlsx")
        code, out = quiet(balance.main, ["--project", str(self.root), "import", "--check"])
        self.assertEqual(code, 1)
        self.assertIn("out of date", out)

    def test_xlsx_source_without_workbooks_fails_the_drift_check(self):
        self.config(engine="other", balance={"source": "xlsx"})
        code, _ = quiet(balance.main, ["--project", str(self.root), "import", "--check"])
        self.assertEqual(code, 1)


class PyramidTests(Project):
    def test_inverted_pyramid_and_unknown_level_fail(self):
        self.config(engine="threejs")
        self.write("src/a.unit.test.ts", "it('a', () => {})\n" * 2)
        self.write("tests/e2e/b.spec.ts", "test('b', () => {})\n" * 12)
        self.write("src/c.test.ts", "it('c', () => {})\n")
        code, out = quiet(pyramid.main, ["--project", str(self.root)])
        self.assertEqual(code, 1)
        self.assertIn("matches no test level", out)
        self.assertIn("pyramid inverted", out)

    def test_godot_preset_counts_test_functions_and_flags_focus(self):
        self.config(engine="godot")
        self.write("tests/unit/test_hp.gd", "func test_a():\n\tpass\nfunc test_b():\n\tpass\n")
        self.write("tests/integration/test_wave.gd", "# SKIP flaky\nfunc test_c():\n\tpass\n")
        counts, problems = pyramid.measure(self.root, gamedev_config.load(self.root)[0]["tests"])
        self.assertEqual(counts["unit"]["cases"], 2)
        self.assertTrue(any("focused or skipped" in p for p in problems))

    def test_godot_project_in_a_subfolder_and_unlevelled_smoke_tests(self):
        self.config(engine="godot")
        self.write("game/tests/unit/test_a.gd", "func test_a():\n\tpass\n")
        self.write("game/tests/inventory_smoke.gd", "func test_b():\n\tpass\n")
        counts, problems = pyramid.measure(self.root, gamedev_config.load(self.root)[0]["tests"])
        self.assertEqual(counts["unit"]["cases"], 1)
        self.assertTrue(any("inventory_smoke.gd: matches no test level" in p for p in problems))


class SizeTests(Project):
    def test_limits(self):
        self.config(engine="other", limits={"max_lines": 3})
        self.write("AGENTS.md", "a\n" * 5)
        self.write(".claude/skills/x/SKILL.md", "---\nname: x\ndescription: " + "d" * 500 + "\n---\nbody\n")
        problems = instruction_size.measure(self.root, gamedev_config.load(self.root)[0]["limits"])
        self.assertTrue(any("AGENTS.md: 5 lines" in p for p in problems))
        self.assertTrue(any("description 500" in p for p in problems))
        self.write(".agentkit-lock.json", json.dumps({"files": {".claude/skills/x/SKILL.md": {}}}))
        skipped = []
        problems = instruction_size.measure(self.root, gamedev_config.load(self.root)[0]["limits"], skipped)
        self.assertFalse(any("description 500" in p for p in problems))
        self.assertEqual(skipped, [".claude/skills/x/SKILL.md"])
        # A lock in a parent folder (the repository root) covers a game in a subfolder; a null list is ignored.
        (self.root / ".git").mkdir()
        game = self.root / "game"
        self.write("game/game-dev.json", json.dumps({"engine": "other"}))
        self.write("game/.claude/skills/y/SKILL.md", "---\nname: y\ndescription: " + "d" * 500 + "\n---\n")
        self.write(".agentkit-lock.json", json.dumps({"files": {"game/.claude/skills/y/SKILL.md": {}}}))
        self.write("game/.agentkit-lock.json", json.dumps({"files": None}))
        skipped = []
        problems = instruction_size.measure(game, gamedev_config.load(game)[0]["limits"], skipped)
        self.assertEqual((problems, skipped), ([], [".claude/skills/y/SKILL.md"]))


class CodeSizeTests(Project):
    def run_check(self, *flags):
        return quiet(code_size.main, ["--project", str(self.root), *flags])

    def test_file_length_warns_then_fails_and_skips_generated_code(self):
        self.config(engine="threejs", code={"exclude": ["src/generated/*"]})
        self.write("src/a.ts", "\n" * 400)
        self.assertEqual(self.run_check(), (0, "code_size: 0 problem(s), 0 warning(s)\n"))
        self.write("src/a.ts", "\n" * 401)
        code, out = self.run_check()
        self.assertEqual(code, 0)
        self.assertIn("warning: src/a.ts: 401 lines", out)
        self.write("src/a.ts", "\n" * 600)
        self.assertEqual(self.run_check()[0], 0)
        self.write("src/a.ts", "\n" * 601)
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("src/a.ts: 601 lines > 600", out)
        self.write("src/a.ts", "")
        for skipped in ("src/generated/map.ts", "node_modules/x/i.js", "tools/game-dev/x.py", ".claude/skills/x/y.py"):
            self.write(skipped, "\n" * 900)
        self.assertEqual(self.run_check()[0], 0)

    def test_long_lines_fail_inside_shaders_but_not_for_imports_and_urls(self):
        self.config(engine="threejs")
        self.write("src/a.ts", "import { a } from '" + "x" * 150 + "';\n// https://example.com/" + "y" * 150 + "\n")
        self.assertEqual(self.run_check()[0], 0)
        self.write("src/a.ts", "const FS = `\n" + "c" * 140 + "\n" + "c" * 141 + "\n`;\nimport 'a'; " + "b();" * 40 + "\n")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertNotIn("src/a.ts:2:", out)
        self.assertIn("src/a.ts:3: 141 characters", out)
        self.assertIn("src/a.ts:5:", out)

    def test_comment_limits_differ_for_code_and_descriptions(self):
        self.config(engine="threejs")
        body = "export const a = 1;\nexport function f() {\n  run();\n%s  run();\n}\n"
        self.write("src/a.ts", body % ("  // why\n" * 2))
        self.assertEqual(self.run_check()[0], 0)
        self.write("src/a.ts", body % ("  // why\n" * 3))
        self.assertIn("src/a.ts:4: comment of 3 lines > 2", self.run_check()[1])
        doc = "const a = 1;\n/**\n" + " * text\n" * 5 + " */\nexport class B {}\n"
        self.write("src/a.ts", doc)
        self.assertEqual(self.run_check()[0], 0)
        self.write("src/a.ts", doc.replace(" */", " * text\n */"))
        self.assertIn("src/a.ts:2: description of 6 lines > 5", self.run_check()[1])
        self.write("src/a.ts", "")
        self.write("src/hp.gd", "extends Node\n\n" + "# why\n" * 5 + "func hit():\n\tpass\n" + "\t# why\n" * 3 + "\tpass\n")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("src/hp.gd:10: comment of 3 lines", out)
        self.assertNotIn("src/hp.gd:3:", out)

    def test_suppressions_need_a_reason(self):
        self.config(engine="threejs")
        self.write("src/a.ts", "// eslint-disable-next-line no-console -- the CLI prints here\nlog();\n"
                               "// @ts-expect-error three.js types lag behind\nx();\n")
        self.assertEqual(self.run_check()[0], 0)
        self.write("src/a.ts", "/* eslint-disable max-lines */\nlog();\n// @ts-ignore\nx();\n")
        code, out = self.run_check()
        self.assertEqual(code, 1)
        self.assertEqual(out.count("suppression without a reason"), 2)

    def test_baseline_only_shrinks(self):
        self.config(engine="threejs")
        path = self.write("src/old.ts", "\n" * 700 + "x" * 200 + "\n")
        self.assertEqual(self.run_check()[0], 1)
        self.assertEqual(self.run_check("--baseline")[0], 0)
        self.assertEqual(self.run_check()[0], 0)
        path.write_text("\n" * 701 + "x" * 200 + "\n")
        self.assertEqual(self.run_check("--baseline")[0], 1)
        self.write("src/new.ts", "\n" * 700)
        path.write_text("\n" * 650)
        self.assertEqual(self.run_check("--baseline")[0], 1)
        recorded = json.loads((self.root / "code-size-baseline.json").read_text())
        self.assertEqual(recorded, {"code_size_baseline": {"src/old.ts": {"lines": [650]}}})
        path.write_text("\n" * 660)
        self.assertIn("the baseline allows 650", self.run_check()[1])
        foreign = self.write("code-size-baseline.json", '{"hud": {"lines": [12, 24]}}')
        self.assertEqual(self.run_check("--baseline")[0], 2)
        self.assertIn("hud", foreign.read_text())

    def test_baseline_does_not_cover_a_larger_problem_of_the_same_kind(self):
        self.config(engine="threejs")
        comment = "f();\n%sf();\n"
        self.write("src/a.ts", "x" * 150 + "\n" + comment % ("// why\n" * 4))
        self.run_check("--baseline")
        self.assertEqual(self.run_check()[0], 0)
        self.write("src/a.ts", "y" * 2000 + "\n" + comment % ("// why\n" * 4))
        self.assertIn("src/a.ts:1: 2000 characters", self.run_check()[1])
        self.write("src/a.ts", "x" * 150 + "\n" + comment % ("// why\n" * 40))
        self.assertIn("comment of 40 lines", self.run_check()[1])

    def test_ordinary_commented_code_passes(self):
        self.config(engine="godot")
        why = "# why\n" * 4
        self.write("src/hero.gd", "extends Node\n" + why + "\n# ---\n# Movement\n# ---\n" + why + "var hp := 1\n" + why
                   + "@export var speed := 2\n" + why + "func _ready() -> void:\n\tpass\n")
        why = "// why\n" * 4
        self.write("src/water.gdshader", "shader_type spatial;\n" + why + "uniform float k;\n" + why + "void vertex() {\n}\n")
        self.write("src/a.ts", "f();\n" + why + "let a = 1;\nclass A {\n" + why + "update(dt: number) {\n}\n}\n")
        self.write("src/A.cs", "class A {\n" + why + "int Direction => 0;\n}\n")
        self.write("src/B.cs", 'class B {\n  string a = @"x ""y""\n// 1\n// 2\n// 3\n";\n}\n')
        self.write("src/r.ts", "const s = `${(() => {\n  if (a) /[/*]/.test(a);\n  f();\n  f();\n  return `${a / b / c}`;\n})()}`;\n")
        self.write("src/doc.py", 'x = 1\nTEXT = """\n# one\n# two\n# three\n"""\n')
        self.write("src/s.ts", "const s = `\n// a\n// b\n// c\n${f(`//`, {a: 1})}\n// d\n`;\nconst q = /[`'\"]/;\nf(); // x\n")
        self.assertEqual(self.run_check(), (0, "code_size: 0 problem(s), 0 warning(s)\n"))

    def test_comments_inside_functions_do_not_pass_as_descriptions(self):
        self.config(engine="threejs")
        for line in ("if (a) {", "const b = 1;", "for (const a of b) {", "run();"):
            self.write("src/a.ts", "function f() {\n" + "  // why\n" * 3 + "  " + line + "\n}\n")
            self.assertIn("src/a.ts:2: comment of 3 lines", self.run_check()[1], line)
        self.write("src/a.ts", "")
        self.write("src/a.css", "b { top: 0; }\na { /* one\ntwo\nthree */\n}\n")
        self.assertIn("src/a.css:2: comment of 3 lines", self.run_check()[1])

    def test_import_and_url_exemptions_are_not_a_way_around(self):
        self.config(engine="threejs")
        long = "a" * 150
        self.write("src/a.ts", "import {\n  a,\n} from './" + long + "';\n")
        self.write("src/b.py", "from x import " + ", ".join(["name"] * 40) + "\n")
        self.assertEqual(self.run_check()[0], 0)
        self.write("src/a.ts", f'export default "{long}";\nexport const A = "{long}";\nconst u = `https://x.io/${{{long}}}`;\n')
        self.assertEqual(self.run_check()[1].count("characters > 140"), 3)

    def test_suppressions_in_other_tools_and_in_strings(self):
        self.config(engine="threejs")
        self.write("src/a.ts", 'const label = "@ts-ignore";\nf();\n// The matrix reads better in rows\n// prettier-ignore\nm();\n')
        self.assertEqual(self.run_check()[0], 0)
        self.write("src/a.ts", "f();\n// prettier-ignore\nm();\n")
        self.write("src/b.py", "x = 1\n# fmt: off\ny = [1,   2]\n# fmt: on\n")
        self.write("src/a.css", "/* stylelint-disable-next-line color-no-hex */\n")
        self.write("src/a.gd", "var a\n# gdlint: disable=max-file-lines\nvar b\n")
        self.write("src/a.py", "x = 1  # type: ignore[arg-type]\ny = 1  # noqa: E501 -- a table row\nimport z  # noqa: E402\n")
        self.assertEqual(self.run_check()[1].count("suppression without a reason"), 5)

    def test_only_root_build_folders_and_addons_are_skipped(self):
        self.config(engine="godot")
        for skipped in ("build/a.ts", "addons/gut/a.gd", "game/addons/gut/a.gd"):
            self.write(skipped, "\n" * 700)
        self.assertEqual(self.run_check()[0], 0)
        self.write("src/build/a.ts", "\n" * 700)
        self.write("src/water.gdshaderinc", "\n" * 700)
        self.assertEqual(self.run_check()[1].count("split it by responsibility"), 2)

    def test_works_without_git(self):
        self.config(engine="threejs")
        self.write("src/a.ts", "\n" * 700)
        with mock.patch.object(code_size.subprocess, "run", side_effect=FileNotFoundError):
            self.assertIn("src/a.ts: 700 lines", self.run_check()[1])
            self.assertEqual(self.run_check("--staged")[0], 2)

    def test_staged_checks_what_will_be_committed(self):
        import shutil
        import subprocess
        if shutil.which("git") is None:
            self.skipTest("git not installed")
        self.config(engine="threejs")
        subprocess.run(["git", "init", "-q"], cwd=self.root, check=True)
        self.write("src/a.ts", "\n" * 601)
        subprocess.run(["git", "add", "src/a.ts"], cwd=self.root, check=True)
        self.write("src/a.ts", "short\n")
        self.write("src/unstaged.ts", "\n" * 700)
        out = self.run_check("--staged")[1]
        self.assertIn("src/a.ts: 601 lines", out)
        self.assertNotIn("unstaged.ts", out)
        subprocess.run(["git", "add", "game-dev.json"], cwd=self.root, check=True)
        self.config(engine="threejs", code={"exclude": ["src/a.ts"]})
        self.assertEqual(self.run_check("--staged")[0], 2)

    def test_bad_limits_are_reported(self):
        self.config(code={"max_lines": "600", "exclude": "src"})
        with self.assertRaises(gamedev_config.ConfigError) as error:
            gamedev_config.load(self.root)
        self.assertIn("code.max_lines", str(error.exception))
        self.assertIn("code.exclude", str(error.exception))


class CheckTests(Project):
    def test_lint_is_required_for_threejs_and_warnings_stay_visible(self):
        args = ["--project", str(self.root), "--skip-tests"]
        self.write("src/a.ts", "\n" * 500)
        self.config(engine="threejs")
        code, out = quiet(check.main, args)
        self.assertEqual(code, 1)
        self.assertIn("[FAIL] lint: commands.lint is empty", out)
        self.assertIn("[pass] code size\n    warning: src/a.ts: 500 lines", out)
        self.config(engine="threejs", commands={"lint": "exit 0"})
        self.assertEqual(quiet(check.main, args)[0], 0)
        self.config(engine="threejs", commands={"lint": "exit 1"})
        self.assertEqual(quiet(check.main, args)[0], 1)
        self.config(engine="threejs", commands={"lint": "   "})
        self.assertEqual(quiet(check.main, args)[0], 1)
        self.config(engine="threejs", commands={"lint": True})
        self.assertIn("commands.lint must be a string", quiet(check.main, args)[1])
        self.config(engine="threejs", commands={"lint": "exit 0"})
        self.write("src/b.ts", ("y" * 150 + "\n") * 50 + "\n" * 600)
        out = quiet(check.main, args)[1]
        self.assertIn("src/b.ts: 650 lines", out)
        self.assertIn("earlier line(s) not shown", out)
        self.write("src/b.ts", "")
        self.config(engine="other")
        code, out = quiet(check.main, args)
        self.assertEqual(code, 0)
        self.assertIn("[skip] lint", out)


class InstallAndAuditTests(Project):
    def test_install_is_idempotent_and_keeps_text_outside_the_section(self):
        self.write("AGENTS.md", "# Game\n\nOwn rule.\n")
        self.write("project.godot", "")
        args = ["--project", str(self.root), "--engine", "godot", "--genre", "tactics", "--balance", "xlsx"]
        code, out = quiet(install.main, args + ["--dry-run"])
        self.assertEqual(code, 0)
        self.assertFalse((self.root / "game-dev.json").exists())
        code, out = quiet(install.main, args)
        self.assertEqual(code, 0, out)
        agents = (self.root / "AGENTS.md").read_text()
        self.assertIn("Own rule.", agents)
        self.assertIn("engine godot, genre tactics", agents)
        self.assertIn("XLSX workbooks", agents)
        self.assertTrue((self.root / "tools/game-dev/delegate.py").is_file())
        self.assertTrue((self.root / "tools/game-dev/prompts/code_review.md").is_file())
        self.assertEqual((self.root / install.CLAUDE_ADAPTER).read_text(), "@AGENTS.md\n")
        code, out = quiet(install.main, args)
        self.assertEqual(code, 0)
        self.assertNotIn("add ", out)
        self.assertNotIn("update ", out)
        self.assertEqual((self.root / "AGENTS.md").read_text(), agents)

    def test_locally_changed_runtime_is_kept_as_conflict(self):
        quiet(install.main, ["--project", str(self.root), "--engine", "other"])
        self.write("tools/game-dev/balance.py", "# adapted\n")
        code, out = quiet(install.main, ["--project", str(self.root), "--engine", "other"])
        self.assertEqual(code, 1)
        self.assertIn("conflict", out)
        self.assertEqual((self.root / "tools/game-dev/balance.py").read_text(), "# adapted\n")

    def test_audit_reports_engine_hardcoded_models_and_suggestions(self):
        self.write("package.json", json.dumps({"dependencies": {"three": "1"}}))
        self.write("scripts/img.sh", "codex exec -m gpt-6.2-sol\n")
        self.write("art/concepts/hero.png", "")
        self.write("assets/sfx/hit.wav", "")
        report = audit.audit(self.root)
        self.assertEqual(report["engine"], "threejs")
        self.assertEqual(report["hardcoded_models"][0]["models"], ["gpt-6.2-sol"])
        names = {s["name"] for s in report["suggest"]}
        self.assertTrue({"art-direction-pass", "sfx-creator", "qa-automation", "astro-preview"} <= names)
        self.assertNotIn("compare-page", names)
        self.assertEqual(report["game_dev"]["runtime"]["delegate.py"], "missing")
        quiet(install.main, ["--project", str(self.root), "--engine", "threejs", "--preview", "web-page"])
        self.assertIn("compare-page", {s["name"] for s in audit.audit(self.root)["suggest"]})
        self.write("tools/game-dev/pyramid.py", "# adapted\n")
        runtime = audit.audit(self.root)["game_dev"]["runtime"]
        self.assertEqual((runtime["delegate.py"], runtime["pyramid.py"]), ("same", "differs"))
        self.write(".claude/skills/game-dev-setup/scripts/gamedev_config.py", "MODEL = 'gpt-6.2-sol'\n")
        files = [h["file"] for h in audit.audit(self.root)["hardcoded_models"]]
        self.assertEqual(files, ["scripts/img.sh"])

    def suggested(self):
        return {s["name"]: s["why"] for s in audit.audit(self.root)["suggest"]}

    def test_audit_names_the_builder_for_each_kind_of_concept(self):
        for quiet_path in ("docs/concepts/mechanics/loop.png", "assets/hero_spritesheet.png", "assets/enemy_front.png"):
            self.write(quiet_path, "")
        names = self.suggested()
        self.assertFalse({"blender-machine", "blender-model-from-sheet", "blender-voxel-character"} & set(names))
        self.write("art/units/goblin_turnaround.png", "")
        self.assertIn("goblin_turnaround", self.suggested()["blender-model-from-sheet"])
        self.write("art/concepts/tank_side.png", "")
        self.assertIn("tank_side", self.suggested()["blender-machine"])
        self.assertNotIn("blender-voxel-character", self.suggested())
        self.write("art/concepts/voxel/knight_character.png", "")
        self.assertIn("knight_character", self.suggested()["blender-voxel-character"])

    def test_audit_offers_the_assets_bundle_for_sound_and_model_needs(self):
        self.assertNotIn("assets", self.suggested())
        self.write("project.godot", "")
        self.assertIn("no audio files yet", self.suggested()["assets"])
        self.write("sounds/hit.ogg", "")
        self.write("models/crate.glb", "")
        self.assertRegex(self.suggested()["assets"], "1 audio files, 1 fbx/glb files")

    def test_audit_ignores_model_names_in_kit_managed_files(self):
        self.write(".claude/skills/other/scripts/run.py", "MODEL = 'claude-opus-5-6'\n")
        self.assertEqual(len(audit.audit(self.root)["hardcoded_models"]), 1)
        self.write(".agentkit-lock.json", json.dumps({"files": {".claude/skills/other/scripts/run.py": {}}}))
        self.assertEqual(audit.audit(self.root)["hardcoded_models"], [])

    def test_audit_reports_the_missing_linter_and_files_over_the_limits(self):
        self.write("src/game.ts", "\n" * 700)
        code = audit.audit(self.root)["code"]
        self.assertEqual((code["linter"], code["formatter"]), ([], []))
        self.assertEqual(code["over_limit"], {"src/game.ts": {"lines": [700]}})
        self.write(".oxlintrc.json", "{}")
        self.write(".prettierrc.json", "{}")
        code = audit.audit(self.root)["code"]
        self.assertEqual((code["linter"], code["formatter"]), ([".oxlintrc.json"], [".prettierrc.json"]))
        for name in (".oxlintrc.jsonc", "oxlint.config.ts", ".biome.jsonc", "eslint.config.mts"):
            self.assertRegex(name, audit.LINTER)
        for name in ("oxfmt.config.mts", ".oxfmtrc.jsonc", ".biome.json"):
            self.assertRegex(name, audit.FORMATTER)

    def test_unknown_force_file_is_a_conflict(self):
        code, out = quiet(install.main, ["--project", str(self.root), "--engine", "other", "--force-file", "nope.py"])
        self.assertEqual(code, 1)
        self.assertIn("not a runtime file", out)

    def test_dot_slash_import_counts_as_adapter(self):
        self.write(install.CLAUDE_ADAPTER, "@./AGENTS.md\n")
        code, out = quiet(install.main, ["--project", str(self.root), "--engine", "other"])
        self.assertEqual(code, 0, out)


if __name__ == "__main__":
    unittest.main()
