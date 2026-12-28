"""Tests for portal.py: python3 -m unittest discover -s <skills dir>/astro-preview/scripts"""
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import textwrap
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "portal.py"
sys.path.insert(0, str(HERE))
import portal  # noqa: E402

GIT_ENV = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@example.test",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@example.test",
    "GIT_CONFIG_GLOBAL": "/dev/null",
    "GIT_CONFIG_SYSTEM": "/dev/null",
}

FAKE_CLAUDE = textwrap.dedent(
    """\
    #!/usr/bin/env python3
    import json, os, subprocess, sys
    from pathlib import Path
    Path(os.environ["FAKE_LOG"]).write_text(json.dumps({"argv": sys.argv[1:], "cwd": os.getcwd()}))
    wiki = Path("docs/wiki")
    (wiki / "01-idea.md").write_text("# Idea\\n\\nDefend the castle with towers.\\n")
    (wiki / "10-new.md").write_text("# New page\\n")
    if os.environ.get("FAKE_OUTSIDE"):
        Path("src.txt").write_text("agent edit outside the wiki")
    if os.environ.get("FAKE_SYMLINK"):
        os.symlink(os.environ["FAKE_SYMLINK"], wiki / "11-link.md")
    if os.environ.get("FAKE_DELETE"):
        (wiki / os.environ["FAKE_DELETE"]).unlink()
    if os.environ.get("FAKE_MOVE"):
        (wiki / "05-entities" / "units").mkdir(parents=True)
        (wiki / "05-entities" / "units" / "scout.md").write_text("# Scout\\n")
        (wiki / os.environ["FAKE_MOVE"]).write_text("\\n")
    for name in filter(None, os.environ.get("FAKE_BLANK", "").split(",")):
        (wiki / name).write_text("")
    if os.environ.get("FAKE_STATE"):
        (wiki / ".state.json").write_text('{"commit": "0000000"}')
    root = os.environ.get("FAKE_ROOT")
    if os.environ.get("FAKE_COMMIT_WIKI"):
        Path(root, "docs/wiki/03-mechanics.md").write_text("# Core Mechanics\\n\\nUser commit during the run.\\n")
        subprocess.run(["git", "-C", root, "commit", "-qam", "user wiki commit"], check=True)
    if os.environ.get("FAKE_CHECKOUT"):
        subprocess.run(["git", "-C", root, "checkout", "-qb", os.environ["FAKE_CHECKOUT"]], check=True)
    if os.environ.get("FAKE_LOCK_INDEX"):
        Path(root, ".git", "index.lock").write_text("")
    if os.environ.get("FAKE_DIRTY"):
        Path(os.environ["FAKE_DIRTY"]).write_text("user edit while the agent ran")
    sys.exit(int(os.environ.get("FAKE_EXIT", "0")))
    """
)


class Project(unittest.TestCase):
    """A git repository on main with one commit, optionally initialised by the skill."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="astro-portal-"))
        self.root = self.tmp / "game"
        self.root.mkdir()
        self.env = {**os.environ, **GIT_ENV}
        for key in ("ASTRO_WIKI_HOOK", "ROADMAP_HOOK"):
            self.env.pop(key, None)
        self.git("init", "-q", "-b", "main")
        (self.root / "README.md").write_text("# Tiny game\n")
        (self.root / "src.txt").write_text("v1\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "init")
        fake = self.tmp / "claude"
        fake.write_text(FAKE_CLAUDE)
        fake.chmod(fake.stat().st_mode | stat.S_IEXEC)
        self.log = self.tmp / "claude.json"
        self.env.update({"ASTRO_CLAUDE": str(fake), "FAKE_LOG": str(self.log)})

    def tearDown(self):
        subprocess.run(["rm", "-rf", str(self.tmp)], check=False)

    def git(self, *args):
        return subprocess.run(["git", *args], cwd=self.root, env=getattr(self, "env", {**os.environ, **GIT_ENV}),
                              check=True, capture_output=True, text=True).stdout.strip()

    def run_portal(self, *args, env=None, check=True):
        result = subprocess.run([sys.executable, str(SCRIPT), *args, "--project", str(self.root)],
                                cwd=self.root, env={**self.env, **(env or {})}, capture_output=True, text=True)
        if check and result.returncode:
            raise AssertionError(f"portal.py {' '.join(args)} failed: {result.stdout}{result.stderr}")
        return result

    def manifest(self):
        return json.loads((self.root / ".astro" / "portal.json").read_text())

    def init_and_commit(self, kind="game"):
        self.run_portal("init", "--type", kind)
        self.git("add", "-A")
        self.git("commit", "-qm", "portal")


class Init(Project):
    def test_creates_manifest_and_game_pages(self):
        self.run_portal("init", "--type", "game", "--sounds", "assets/audio,sfx", "--run", "npm run play")
        self.assertEqual(self.manifest(), {
            "version": 1, "type": "game", "wiki": "docs/wiki", "sounds": ["assets/audio", "sfx"],
            "run": "npm run play", "autoUpdate": True, "model": "claude-sonnet-5-5", "effort": "medium"})
        pages = sorted(p.name for p in (self.root / "docs" / "wiki").glob("*.md"))
        self.assertEqual(pages[:3], ["01-idea.md", "02-concepts.md", "03-mechanics.md"])
        self.assertIn("04-game-loop.md", pages)
        self.assertTrue((self.root / "docs/wiki/01-idea.md").read_text().startswith("# Idea\n"))

    def test_app_template_has_app_sections(self):
        self.run_portal("init", "--type", "app")
        pages = sorted(p.name for p in (self.root / "docs" / "wiki").glob("*.md"))
        self.assertIn("04-user-flows.md", pages)
        self.assertNotIn("03-mechanics.md", pages)

    def test_never_overwrites(self):
        (self.root / ".astro").mkdir()
        (self.root / ".astro" / "portal.json").write_text('{"type": "app", "custom": 1}')
        (self.root / "docs" / "wiki").mkdir(parents=True)
        (self.root / "docs/wiki/01-idea.md").write_text("mine")
        self.run_portal("init", "--type", "game")
        self.assertEqual(self.manifest(), {"type": "app", "custom": 1})
        self.assertEqual((self.root / "docs/wiki/01-idea.md").read_text(), "mine")

    def test_rejects_unknown_type_and_bad_paths(self):
        self.assertNotEqual(self.run_portal("init", "--type", "film", check=False).returncode, 0)
        self.assertNotEqual(self.run_portal("init", "--type", "game", "--wiki", "../x", check=False).returncode, 0)
        self.assertNotEqual(self.run_portal("init", "--type", "game", "--sounds", "a,.hidden", check=False).returncode, 0)
        self.assertNotEqual(self.run_portal("init", "--type", "game", "--run", "a\nb", check=False).returncode, 0)
        self.assertFalse((self.root / ".astro").exists())


class ManifestParity(unittest.TestCase):
    """portal.py rejects what Astro Preview's reader (shared/portal.ts parseManifest) rejects."""

    def check(self, raw):
        root = Path(tempfile.mkdtemp(prefix="astro-manifest-"))
        try:
            (root / ".astro").mkdir()
            (root / ".astro" / "portal.json").write_text(json.dumps(raw))
            return portal.load_manifest(root)
        finally:
            subprocess.run(["rm", "-rf", str(root)], check=False)

    def test_rejections(self):
        for raw in ({"type": "film"}, {"type": "game", "wiki": "../x"}, {"type": "game", "run": "a\nb"},
                    {"type": "game", "run": "x" * 501}, {"type": "game", "sounds": [f"s{i}" for i in range(17)]},
                    {"type": "game", "autoUpdate": "yes"}, {"type": "game", "model": "Bad Model"},
                    {"type": "game", "effort": "max"}, {"type": "game", "version": 2}):
            with self.assertRaises(portal.PortalError, msg=raw):
                self.check(raw)

    def test_defaults(self):
        self.assertEqual(self.check({"type": "game"}), {
            "version": 1, "type": "game", "wiki": "docs/wiki", "sounds": [], "autoUpdate": True,
            "model": "claude-sonnet-5-5", "effort": "medium"})


class Toggle(Project):
    def test_disable_and_enable_keep_other_keys(self):
        self.run_portal("init", "--type", "game")
        data = self.manifest()
        data["custom"] = "kept"
        (self.root / ".astro/portal.json").write_text(json.dumps(data))
        self.run_portal("disable")
        self.assertEqual(self.manifest()["autoUpdate"], False)
        self.assertEqual(self.manifest()["custom"], "kept")
        self.run_portal("enable")
        self.assertEqual(self.manifest()["autoUpdate"], True)


class Subfolder(Project):
    def test_a_project_in_a_repository_subfolder_keeps_its_portal_there(self):
        game = self.root / "game"
        game.mkdir()
        (game / "main.txt").write_text("v1\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "game folder")
        subprocess.run([sys.executable, str(SCRIPT), "init", "--type", "game", "--project", str(game)],
                       env=self.env, check=True, capture_output=True)
        self.assertTrue((game / ".astro" / "portal.json").is_file())
        self.assertFalse((self.root / ".astro").exists())
        self.git("add", "-A")
        self.git("commit", "-qm", "portal")
        subprocess.run([sys.executable, str(SCRIPT), "update", "--project", str(game / "docs")], env=self.env,
                       check=True, capture_output=True, cwd=game)
        call = json.loads(self.log.read_text())
        self.assertTrue(call["cwd"].endswith("/game"))
        self.assertEqual(sorted(self.git("show", "--name-only", "--format=", "HEAD").split()),
                         ["game/docs/wiki/.state.json", "game/docs/wiki/01-idea.md", "game/docs/wiki/10-new.md"])


class SharedRepository(Project):
    def test_two_projects_in_one_repository_keep_their_own_hooks(self):
        a, b = self.root.resolve() / "a", self.root.resolve() / "b"
        for folder in (a, b):
            folder.mkdir()
            subprocess.run([sys.executable, str(SCRIPT), "init", "--type", "app", "--project", str(folder)],
                           env=self.env, check=True, capture_output=True)
        for folder in (a, b):
            subprocess.run([sys.executable, str(SCRIPT), "hook", "install", "--project", str(folder)],
                           env=self.env, check=True, capture_output=True)
        text = (self.root / ".git" / "hooks" / "post-commit").read_text()
        self.assertIn(f"--project '{a}'", text)
        self.assertIn(f"--project '{b}'", text)
        self.assertTrue(portal.hook_installed(a) and portal.hook_installed(b))
        self.assertNotEqual(portal.lock_path(a), portal.lock_path(b))
        subprocess.run([sys.executable, str(SCRIPT), "hook", "remove", "--project", str(a)], env=self.env,
                       check=True, capture_output=True)
        self.assertFalse(portal.hook_installed(a))
        self.assertTrue(portal.hook_installed(b))


class Hooks(Project):
    def hook(self, name):
        return (self.root / ".git" / "hooks" / name).read_text()

    def test_install_is_idempotent_and_keeps_existing_hooks(self):
        existing = self.root / ".git" / "hooks" / "post-commit"
        existing.write_text("#!/bin/sh\necho roadmap\n")
        self.run_portal("hook", "install")
        self.run_portal("hook", "install")
        for name in ("post-commit", "post-merge"):
            text = self.hook(name)
            self.assertEqual(text.count(portal.HOOK_BEGIN), 1, name)
            self.assertIn("--hook --background", text)
            self.assertTrue(os.access(self.root / ".git" / "hooks" / name, os.X_OK))
        self.assertIn("echo roadmap", self.hook("post-commit"))
        self.run_portal("hook", "remove")
        self.assertEqual(self.hook("post-commit"), "#!/bin/sh\necho roadmap\n")
        self.assertFalse((self.root / ".git" / "hooks" / "post-merge").exists())

    def test_refuses_hook_managers_and_non_shell_hooks_unless_forced(self):
        self.git("config", "core.hooksPath", ".husky")
        result = self.run_portal("hook", "install", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("core.hooksPath", result.stderr)
        self.assertIn("--hook --background", result.stderr)
        self.assertFalse((self.root / ".husky").exists())
        self.git("config", "--unset", "core.hooksPath")
        node = self.root / ".git" / "hooks" / "post-merge"
        node.write_text("#!/usr/bin/env node\nconsole.log(1)\n")
        self.assertNotEqual(self.run_portal("hook", "install", check=False).returncode, 0)
        self.assertEqual(node.read_text(), "#!/usr/bin/env node\nconsole.log(1)\n")

    def test_the_hook_names_the_project_folder(self):
        self.run_portal("hook", "install")
        self.assertIn(f"--project '{self.root.resolve()}'", self.hook("post-commit"))

    def test_remove_keeps_text_around_the_block(self):
        self.run_portal("hook", "install")
        path = self.root / ".git" / "hooks" / "post-commit"
        path.write_text(path.read_text() + "echo after\n")
        self.run_portal("hook", "remove")
        self.assertEqual(path.read_text(), "#!/bin/sh\necho after\n")

    def test_commits_still_succeed_when_the_hook_cannot_run(self):
        self.run_portal("hook", "install")
        (self.root / ".astro").mkdir()
        (self.root / ".astro" / "portal.json").write_text("{ broken")
        (self.root / "src.txt").write_text("v2\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "with a broken manifest")
        self.assertEqual(self.git("log", "-1", "--format=%s"), "with a broken manifest")
        self.assertFalse(self.log.exists())


class Update(Project):
    def setUp(self):
        super().setUp()
        self.init_and_commit()

    def test_updates_in_a_snapshot_and_commits_only_the_wiki(self):
        (self.root / "staged.txt").write_text("user work")
        self.git("add", "staged.txt")
        (self.root / "src.txt").write_text("unstaged user edit\n")
        head = self.git("rev-parse", "HEAD")
        self.run_portal("update")
        call = json.loads(self.log.read_text())
        self.assertNotEqual(Path(call["cwd"]).resolve(), self.root.resolve())
        argv = call["argv"]
        self.assertEqual(argv[0], "-p")
        self.assertEqual(argv[argv.index("--model") + 1], "claude-sonnet-5-5")
        self.assertEqual(argv[argv.index("--effort") + 1], "medium")
        allowed = argv[argv.index("--allowedTools") + 1:]
        self.assertIn("Edit(docs/wiki/**)", allowed)
        self.assertFalse(any(tool.startswith("Write(") for tool in allowed), "the CLI accepts only Edit(path) rules")
        self.assertNotIn("Edit", allowed)
        self.assertNotIn("Bash", allowed)
        self.assertEqual(self.git("log", "-1", "--format=%s"), f"Wiki: update for {head[:7]}")
        self.assertEqual(sorted(self.git("show", "--name-only", "--format=", "HEAD").split()),
                         ["docs/wiki/.state.json", "docs/wiki/01-idea.md", "docs/wiki/10-new.md"])
        state = json.loads((self.root / "docs/wiki/.state.json").read_text())
        self.assertEqual(state["commit"], head)
        self.assertEqual((self.root / "src.txt").read_text(), "unstaged user edit\n")
        self.assertIn("A  staged.txt", self.git("status", "--porcelain"))

    def test_agent_edits_outside_the_wiki_are_discarded(self):
        self.run_portal("update", env={"FAKE_OUTSIDE": "1"})
        self.assertEqual((self.root / "src.txt").read_text(), "v1\n")
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertTrue(self.git("log", "-1", "--format=%s").startswith("Wiki: update"))

    def test_failed_agent_run_commits_nothing(self):
        before = self.git("rev-parse", "HEAD")
        result = self.run_portal("update", env={"FAKE_EXIT": "3"}, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.assertFalse((self.root / "docs/wiki/.state.json").exists())

    def test_skips_when_wiki_has_uncommitted_edits(self):
        (self.root / "docs/wiki/01-idea.md").write_text("my unsaved edit")
        before = self.git("rev-parse", "HEAD")
        result = self.run_portal("update", check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("uncommitted", result.stderr + result.stdout)
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.assertFalse(self.log.exists())

    def test_agent_cannot_smuggle_symlinks_or_state_and_can_delete_pages(self):
        secret = self.tmp / "secret.md"
        secret.write_text("# Secret\n")
        self.run_portal("update", env={"FAKE_SYMLINK": str(secret), "FAKE_DELETE": "02-concepts.md",
                                       "FAKE_STATE": "1"})
        wiki = self.root / "docs" / "wiki"
        self.assertFalse((wiki / "11-link.md").exists())
        self.assertFalse((wiki / "02-concepts.md").exists())
        self.assertNotIn("docs/wiki/02-concepts.md", self.git("ls-files"))
        state = json.loads((wiki / ".state.json").read_text())
        self.assertEqual(state["commit"], self.git("rev-parse", "HEAD~1"))

    def test_user_edits_during_the_run_win(self):
        before = self.git("rev-parse", "HEAD")
        page = self.root / "docs" / "wiki" / "01-idea.md"
        result = self.run_portal("update", env={"FAKE_DIRTY": str(page)}, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(page.read_text(), "user edit while the agent ran")
        self.assertEqual(self.git("rev-parse", "HEAD"), before)
        self.assertFalse((self.root / "docs/wiki/10-new.md").exists())

    def test_a_held_lock_skips_and_a_stale_lock_is_reclaimed(self):
        lock = portal.lock_path(self.root)
        lock.write_text("123")
        result = self.run_portal("update")
        self.assertIn("Another wiki update is running", result.stdout)
        self.assertFalse(self.log.exists())
        old = time.time() - portal.LOCK_TTL - 60
        os.utime(lock, (old, old))
        self.run_portal("update")
        self.assertTrue(self.log.exists())
        self.assertFalse(lock.exists())

    def test_update_without_a_manifest_fails_but_the_hook_stays_silent(self):
        (self.root / ".astro" / "portal.json").write_text("{ broken")
        self.assertEqual(self.run_portal("update", check=False).returncode, 1)
        self.assertEqual(self.run_portal("update", "--hook", check=False).returncode, 0)
        self.assertFalse(self.log.exists())

    def test_a_wiki_commit_made_during_the_run_is_never_reverted(self):
        result = self.run_portal("update", env={"FAKE_COMMIT_WIKI": "1", "FAKE_ROOT": str(self.root)}, check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("committed during the update", result.stderr)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "user wiki commit")
        self.assertIn("User commit during the run.", (self.root / "docs/wiki/03-mechanics.md").read_text())
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_a_branch_switch_during_the_run_commits_nothing(self):
        result = self.run_portal("update", env={"FAKE_CHECKOUT": "feature", "FAKE_ROOT": str(self.root)},
                                 check=False)
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(self.git("log", "-1", "--format=%s"), "portal")
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_an_io_failure_while_copying_rolls_back(self):
        before = (self.root / "docs/wiki/01-idea.md").read_text()
        real = portal.shutil.copyfile
        calls = []

        def failing(src, dst):
            calls.append(dst)
            if len(calls) == 2:
                raise OSError("disk full")
            return real(src, dst)

        portal.shutil.copyfile = failing
        cwd = os.getcwd()
        saved = dict(os.environ)
        try:
            os.environ.update(self.env)
            with self.assertRaises(OSError):
                portal.update_once(self.root, portal.load_manifest(self.root), commit=True)
        finally:
            portal.shutil.copyfile = real
            os.environ.clear()
            os.environ.update(saved)
            os.chdir(cwd)
        self.assertEqual((self.root / "docs/wiki/01-idea.md").read_text(), before)
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_a_failed_commit_rolls_back_what_it_wrote(self):
        before = (self.root / "docs/wiki/01-idea.md").read_text()
        result = self.run_portal("update", env={"FAKE_LOCK_INDEX": "1", "FAKE_ROOT": str(self.root)}, check=False)
        self.assertNotEqual(result.returncode, 0)
        (self.root / ".git" / "index.lock").unlink()
        self.assertEqual((self.root / "docs/wiki/01-idea.md").read_text(), before)
        self.assertFalse((self.root / "docs/wiki/10-new.md").exists())
        self.assertFalse((self.root / "docs/wiki/.state.json").exists())
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.run_portal("update")
        self.assertTrue(self.git("log", "-1", "--format=%s").startswith("Wiki: update"))

    def test_ignored_files_and_tracked_symlinks_in_the_wiki_survive(self):
        wiki = self.root / "docs" / "wiki"
        (self.root / ".gitignore").write_text("docs/wiki/draft.md\n")
        (wiki / "draft.md").write_text("local draft")
        os.symlink("01-idea.md", wiki / "00-alias.md")
        self.git("add", "-A")
        self.git("commit", "-qm", "draft rules")
        self.run_portal("update")
        self.assertEqual((wiki / "draft.md").read_text(), "local draft")
        self.assertTrue((wiki / "00-alias.md").is_symlink())
        self.assertIn("docs/wiki/00-alias.md", self.git("ls-files"))

    def test_full_rebuilds_an_up_to_date_wiki_from_scratch(self):
        self.run_portal("update")
        self.log.unlink()
        self.run_portal("update", "--full")
        self.assertTrue(self.log.exists())
        prompt = json.loads(self.log.read_text())["argv"][1]
        self.assertIn("read the README, the docs and the source tree", prompt)
        self.assertEqual(self.git("log", "--format=%s").count("Wiki: update"), 2, "one full round, not three")

    def test_prompt_asks_for_the_project_visuals(self):
        prompt = portal.build_prompt(self.root, portal.load_manifest(self.root))
        self.assertIn("![", prompt)
        self.assertIn("Concepts & Art", prompt)
        self.assertIn(".glb", prompt)
        self.assertIn("only files that exist", prompt)

    def test_up_to_date_after_an_update_until_code_changes(self):
        self.run_portal("update")
        self.log.unlink()
        self.run_portal("update")
        self.assertFalse(self.log.exists(), "nothing new outside the wiki")
        (self.root / "src.txt").write_text("v2\n")
        self.git("commit", "-qam", "code")
        self.run_portal("update")
        self.assertTrue(self.log.exists())

    def test_a_page_moves_into_its_section_by_leaving_the_old_file_empty(self):
        (self.root / "docs/wiki/12-scout.md").write_text("# Scout\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "flat page")
        self.env["FAKE_MOVE"] = "12-scout.md"
        self.run_portal("update")
        self.assertFalse((self.root / "docs/wiki/12-scout.md").exists())
        self.assertTrue((self.root / "docs/wiki/05-entities/units/scout.md").is_file())
        self.assertEqual(self.git("status", "--porcelain"), "")
        status = json.loads(self.run_portal("status", "--json").stdout)
        self.assertIn("05-entities/units/scout.md", status["pages"])
        self.assertNotIn("12-scout.md", status["pages"])

    def test_blanked_pages_without_new_ones_and_blanked_sections_are_kept(self):
        wiki = self.root / "docs/wiki"
        for name in ("12-scout.md", "13-archer.md"):
            (wiki / name).write_text(f"# {name}\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "flat pages")
        # The fake agent writes one new page (10-new.md), so two blank ones cannot both have moved.
        self.run_portal("update", env={"FAKE_BLANK": "12-scout.md,13-archer.md"})
        self.assertEqual((wiki / "12-scout.md").read_text(), "# 12-scout.md\n")
        self.assertEqual((wiki / "13-archer.md").read_text(), "# 13-archer.md\n")
        (self.root / "src.txt").write_text("v2\n")
        self.git("commit", "-qam", "code")
        self.run_portal("update", env={"FAKE_MOVE": "12-scout.md", "FAKE_BLANK": "05-entities.md"})
        self.assertIn("# ", (wiki / "05-entities.md").read_text())

    def test_a_page_moved_into_an_ignored_folder_is_still_committed(self):
        (self.root / ".gitignore").write_text("units/\n")
        (self.root / "docs/wiki/12-scout.md").write_text("# Scout\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "ignore")
        self.run_portal("update", env={"FAKE_MOVE": "12-scout.md"})
        self.assertIn("docs/wiki/05-entities/units/scout.md", self.git("ls-files"))

    def test_page_names_outside_ascii_do_not_break_updates(self):
        (self.root / "docs/wiki/café.md").write_text("# Café\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "page")
        self.run_portal("update")
        self.assertTrue((self.root / "docs/wiki/café.md").is_file())

    def test_prompt_keeps_single_things_out_of_the_top_level(self):
        folder = self.root / "docs/wiki/05-entities/units"
        folder.mkdir(parents=True)
        (folder / "scout.md").write_text("# Scout\n")
        prompt = portal.build_prompt(self.root, portal.load_manifest(self.root))
        self.assertIn("docs/wiki/05-entities/units/scout.md", prompt)
        self.assertIn("one page per unit", prompt)
        self.assertIn("never at the top level", prompt)

    def test_prompt_lists_pages_sections_and_changes(self):
        self.run_portal("update")
        (self.root / "src.txt").write_text("v2\n")
        self.git("commit", "-qam", "Add the castle gate")
        prompt = portal.build_prompt(self.root, portal.load_manifest(self.root))
        self.assertIn("docs/wiki/01-idea.md", prompt)
        self.assertIn("Core Mechanics", prompt)
        self.assertIn("Add the castle gate", prompt)
        self.assertIn("English", prompt)
        self.assertIn("under 8,000 characters", prompt)


class HookGuards(Project):
    def setUp(self):
        super().setUp()
        self.init_and_commit()

    def test_hook_mode_respects_auto_update_branch_and_recursion(self):
        self.run_portal("disable")
        self.git("commit", "-qam", "off")
        self.run_portal("update", "--hook")
        self.assertFalse(self.log.exists(), "autoUpdate false")
        self.run_portal("enable")
        self.git("commit", "-qam", "on")
        self.git("checkout", "-qb", "feature")
        self.run_portal("update", "--hook")
        self.assertFalse(self.log.exists(), "not main")
        self.git("checkout", "-q", "main")
        self.run_portal("update", "--hook", env={"ASTRO_WIKI_HOOK": "1"})
        self.assertFalse(self.log.exists(), "recursive call")
        self.run_portal("update", "--hook")
        self.assertTrue(self.log.exists())

    def test_hook_mode_skips_rebases_and_detached_heads_but_runs_on_master(self):
        (self.root / ".git" / "rebase-merge").mkdir()
        self.run_portal("update", "--hook")
        self.assertFalse(self.log.exists(), "rebase in progress")
        (self.root / ".git" / "rebase-merge").rmdir()
        self.git("checkout", "-q", "--detach")
        self.run_portal("update", "--hook")
        self.assertFalse(self.log.exists(), "detached HEAD")
        self.git("checkout", "-qb", "master")
        self.run_portal("update", "--hook")
        self.assertTrue(self.log.exists(), "master")

    def test_hook_mode_skips_worktrees(self):
        other = self.tmp / "wt"
        self.git("worktree", "add", "-q", "-b", "main2", str(other))
        result = subprocess.run([sys.executable, str(SCRIPT), "update", "--hook", "--project", str(other)],
                                cwd=other, env=self.env, capture_output=True, text=True)
        self.assertEqual(result.returncode, 0)
        self.assertFalse(self.log.exists())

    def test_installed_hook_updates_in_background_after_a_commit_on_main(self):
        self.run_portal("hook", "install")
        (self.root / "src.txt").write_text("v2\n")
        self.git("commit", "-qam", "code")
        lock = portal.lock_path(self.root)
        for _ in range(150):
            if self.git("log", "-1", "--format=%s").startswith("Wiki: update") and not lock.exists():
                break
            time.sleep(0.1)
        self.assertTrue(self.git("log", "-1", "--format=%s").startswith("Wiki: update"))
        self.assertEqual(self.git("log", "-2", "--format=%s").splitlines()[1], "code")
        time.sleep(0.5)
        log = (self.root / ".git" / "astro-wiki.log").read_text()
        self.assertEqual(log.count("--- "), 1, "the wiki commit must not start another update")
        self.assertEqual(self.git("log", "--format=%s").count("Wiki: update"), 1)


class Status(Project):
    def test_reports_manifest_hook_and_staleness(self):
        self.init_and_commit()
        data = json.loads(self.run_portal("status", "--json").stdout)
        self.assertEqual(data["manifest"]["type"], "game")
        self.assertEqual(data["hook"], False)
        self.assertIsNone(data["stale"])
        self.run_portal("update")
        self.assertEqual(json.loads(self.run_portal("status", "--json").stdout)["stale"], False)


class Register(unittest.TestCase):
    """register finds Astro Preview's CLI through --astro-dir or ASTRO_PREVIEW_DIR, never a fixed home path."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="astro-register-"))
        self.astro = self.tmp / "astro"
        (self.astro / "bin").mkdir(parents=True)
        self.calls = self.tmp / "calls.json"
        (self.astro / "bin" / "viewer.mjs").write_text(
            "import { writeFileSync } from 'node:fs';\n"
            "writeFileSync(process.env.FAKE_LOG, JSON.stringify(process.argv.slice(2)));\n")
        self.project = self.tmp / "game"
        self.project.mkdir()
        subprocess.run(["git", "init", "-q", "-b", "main"], cwd=self.project, check=True)

    def tearDown(self):
        subprocess.run(["rm", "-rf", str(self.tmp)], check=False)

    def register(self, *args, env=None):
        base = {k: v for k, v in os.environ.items() if k != "ASTRO_PREVIEW_DIR"}
        return subprocess.run([sys.executable, str(SCRIPT), "register", "--project", str(self.project), *args],
                              capture_output=True, text=True, env={**base, "FAKE_LOG": str(self.calls), **(env or {})})

    @unittest.skipUnless(shutil.which("node"), "node is not installed")
    def test_uses_the_flag_or_the_environment(self):
        for args, env in ((("--astro-dir", str(self.astro), "--name", "Tiny"), None),
                          (("--name", "Tiny"), {"ASTRO_PREVIEW_DIR": str(self.astro)})):
            self.calls.unlink(missing_ok=True)
            result = self.register(*args, env=env)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(self.calls.read_text()),
                             ["project", "add", "Tiny", "--root", str(self.project.resolve()), "--json"])

    def test_reports_a_missing_checkout(self):
        result = self.register("--astro-dir", str(self.tmp / "missing"))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("ASTRO_PREVIEW_DIR", result.stderr)


if __name__ == "__main__":
    unittest.main()
