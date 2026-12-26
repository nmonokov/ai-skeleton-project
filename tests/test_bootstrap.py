"""The bootstrap in an empty folder, a fresh repository and an existing project."""

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKELETON = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKELETON))
import bootstrap  # noqa: E402
OWN_SETTINGS = {"model": "opus", "permissions": {"allow": ["Bash(make:*)"], "deny": ["Read(.env)"]},
                "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "echo mine"}]}]}}


class Bootstrap(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.base = Path(os.path.realpath(folder.name))
        self.target = self.base / "shop"
        settings = self.base / "gitconfig"
        settings.write_text("[user]\nname = Test\nemail = test@example.invalid\n[core]\nautocrlf = false\n", encoding="utf-8")
        self.environment = {key: value for key, value in os.environ.items() if not key.startswith(("GIT_", "CLAUDE"))}
        self.environment.update(GIT_CONFIG_GLOBAL=str(settings), GIT_CONFIG_NOSYSTEM="1",
                                HARNESS_HOME=str(self.base / "home"))
        self.bare = ["--name", "Shop", "--summary", "Sells books", "--domains", "cart=Cart; account=Sign-in"]
        self.basics = [*self.bare, "--groups", "core"]

    def run_in(self, folder, *command):
        return subprocess.run(list(map(str, command)), cwd=folder, env=self.environment, capture_output=True, text=True,
                              encoding="utf-8")

    def bootstrap(self, *arguments, folder=None):
        return self.run_in(folder or self.target, sys.executable, SKELETON / "bootstrap.py", *arguments)

    def ok(self, *arguments, folder=None):
        result = self.bootstrap(*arguments, folder=folder)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def refused(self, *arguments):
        """The message of a refusal that changed nothing."""
        before = self.files()
        result = self.bootstrap(*arguments)
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertEqual(self.files(), before)
        return result.stderr

    def files(self):
        return {path.relative_to(self.target).as_posix(): path.read_bytes() for path in self.target.rglob("*")
                if path.is_file() and ".git" not in path.relative_to(self.target).parts}

    def git(self, *arguments):
        result = self.run_in(self.target, "git", *arguments)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def write(self, path, text):
        file = self.target / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8", newline="\n")

    def read(self, path):
        return (self.target / path).read_text(encoding="utf-8")

    def problems(self):
        """What check reports besides the places to adapt; there must be some of those."""
        done = self.run_in(self.target, sys.executable, "harness", "check", "--json")
        found = json.loads(done.stdout)
        self.assertTrue([problem for problem in found if "ADAPT" in problem["message"]])
        return [problem for problem in found if "ADAPT" not in problem["message"]]

    def existing_project(self, branch="main"):
        self.target.mkdir()
        self.git("init", "--quiet", "-b", branch)
        self.write("CLAUDE.md", "# Mine\n")
        self.write("README.md", "# Shop\n")
        self.write("docs/plan.md", "# Plan\n")
        self.write("src/notes.md", "# Notes\n")
        self.write("src/app.py", "print(1)\n")
        self.write(".gitignore", "node_modules/\n.env")
        self.write(".gitattributes", "*.psd filter=lfs -text\n")
        self.write(".claude/settings.json", json.dumps(OWN_SETTINGS))
        for number in range(7):
            self.write(f"content/post-{number}.md", "# Post\n")
        self.git("add", "-A")
        self.git("commit", "--quiet", "-m", "mine")

    # New projects

    def test_new_folder_needs_only_adapting(self):
        self.ok(self.target, *self.basics, "--groups", "core,code", "--categories", "Assets/Music", folder=self.base)
        self.assertNotIn("{{", self.read("CLAUDE.md"))
        config = json.loads(self.read("harness.json"))
        self.assertEqual(config["domains"], {"cart": "Cart", "account": "Sign-in"})
        self.assertEqual(config["categories"][3:], [{"name": "Assets", "kind": "discovery", "parent": None},
                                                {"name": "Music", "kind": "discovery", "parent": "Assets"}])
        for path in (".claude/rules/LICENSE-oh-my-claudecode", ".claude/rules/harness.md", "harness/LICENSE",
                     ".claude/skills/task-session/SKILL.md", ".git/hooks/pre-commit", "project/tasks/in-progress/.gitkeep",
                     "project/issues/closed/.gitkeep", "project/knowledge/cart/.gitkeep", "project/discovery/music/.gitkeep"):
            self.assertTrue((self.target / path).is_file(), path)
        self.assertFalse((self.target / "LICENSE").exists())
        self.assertFalse((self.target / ".github").exists())
        self.assertEqual(self.problems(), [])
        self.assertEqual(self.git("status", "--porcelain"), "")
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")

    def test_without_groups_only_the_harness_comes(self):
        self.ok(self.target, *self.bare, folder=self.base)
        self.assertEqual(set(json.loads(self.read(".claude/catalog-origin.json"))),
                         {"harness", "category-session", "discovery-session", "task-session", "github"})
        self.assertFalse((self.target / ".claude/agents").exists())
        self.assertNotIn("## Agents", self.read("CLAUDE.md"))
        self.assertEqual(self.problems(), [])
        self.assertNotIn("to do by hand", self.ok(".", "--add", "scout"))
        text = self.read("CLAUDE.md")
        self.assertLess(text.index("| `scout` |"), text.index("## Skills and rules"))

    def test_recommended_parts_can_be_left_out(self):
        left_out = "stop-slop,cold-reader,architect,reviewer,minimal-code"
        self.ok(self.target, *self.bare, "--groups", "core,code", "--exclude", left_out, folder=self.base)
        self.assertFalse(set(left_out.split(",")) & set(json.loads(self.read(".claude/catalog-origin.json"))))

    def test_hook_command_runs_in_sh(self):
        self.ok(self.target, *self.bare, folder=self.base)
        settings = json.loads(self.read(".claude/settings.json"))
        shell = shutil.which("sh")
        if not shell:
            self.skipTest("no sh here")
        self.environment["CLAUDE_PROJECT_DIR"] = str(self.target)
        done = subprocess.run([shell, "-c", settings["hooks"]["SessionStart"][0]["hooks"][0]["command"]], cwd=self.base,
                              input=json.dumps({"session_id": "s", "cwd": str(self.target)}), env=self.environment,
                              capture_output=True, text=True, encoding="utf-8")
        self.assertIn("# Shop", done.stdout, done.stderr)

    def test_current_folder_with_a_fresh_repository(self):
        self.target.mkdir()
        self.git("init", "--quiet", "-b", "trunk")
        self.ok(".", *self.basics)
        self.assertEqual(json.loads(self.read("harness.json"))["main_branch"], "trunk")
        self.assertEqual(self.problems(), [])
        self.assertEqual(self.git("status", "--porcelain"), "")

    def test_files_that_were_never_committed_stay_out_of_the_first_commit(self):
        self.write("secret.txt", "key\n")
        self.assertIn("1 files that were there before", self.ok(".", *self.basics))
        self.assertEqual(self.git("status", "--porcelain"), "?? secret.txt")

    # Existing projects

    def test_existing_project_keeps_its_files(self):
        self.existing_project("master")
        before = self.files()
        output = self.ok(".", *self.basics)
        after = self.files()
        merged = {".gitignore", ".gitattributes", ".claude/settings.json"}
        self.assertEqual([path for path in before if after[path] != before[path] and path not in merged], [])
        self.assertIn("CLAUDE.md was there already", output)
        self.assertIn("| `architect` | discovery |", output)
        self.assertEqual(self.read(".gitignore").split("\n")[:3], ["node_modules/", ".env", ".claude/worktrees/"])
        self.assertTrue(self.read(".gitattributes").endswith("*.psd filter=lfs -text\n"))

        settings = json.loads(self.read(".claude/settings.json"))
        self.assertEqual(settings["model"], "opus")
        self.assertEqual(settings["permissions"], {"allow": ["Bash(make:*)", "Bash(python harness:*)",
                                                             "Bash(python3 harness:*)"],
                                                   "deny": ["Read(.env)"]})
        self.assertEqual([group["hooks"][0]["command"] for group in settings["hooks"]["Stop"]],
                         ["echo mine", '"$(command -v python || command -v python3)" "$CLAUDE_PROJECT_DIR/harness" hook Stop'])
        self.assertEqual(settings["worktree"], {"bgIsolation": "none"})

        config = json.loads(self.read("harness.json"))
        self.assertEqual(config["main_branch"], "master")
        self.assertEqual(config["markdown_allowed"][-2:], ["content/**", "src/notes.md"])
        self.assertEqual(self.problems(), [])
        self.assertIn("nothing was committed", output)
        self.assertEqual(self.git("rev-list", "--count", "HEAD"), "1")

    def test_part_with_the_same_name_stays(self):
        self.write(".claude/skills/stop-slop/SKILL.md", "mine\n")
        self.assertIn(".claude/skills/stop-slop was there already", self.ok(".", *self.basics))
        self.assertEqual(self.read(".claude/skills/stop-slop/SKILL.md"), "mine\n")
        self.assertFalse((self.target / ".claude/skills/stop-slop/references").exists())
        self.assertNotIn("stop-slop", json.loads(self.read(".claude/catalog-origin.json")))

    def test_other_pre_commit_hooks_stay(self):
        self.existing_project()
        self.write(".git/hooks/pre-commit", "#!/bin/sh\necho mine\n")
        output = self.ok(".", *self.basics)
        self.assertIn(".git/hooks/pre-commit: yours stays", output)
        self.assertIn("to pre-commit: [ ! -f harness/github.py ] || python harness git-hook pre-commit || exit 1", output)
        self.assertIn("echo mine", self.read(".git/hooks/pre-commit"))

    def test_branches_without_the_harness_still_take_commits(self):
        self.existing_project()
        self.git("branch", "older")
        self.ok(".", *self.basics)
        self.assertTrue((self.target / ".git/hooks/pre-push").is_file())
        self.git("worktree", "add", "--quiet", str(self.base / "older"), "older")
        done = self.run_in(self.base / "older", "git", "commit", "--allow-empty", "-m", "still works")
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_the_hook_of_git_lfs_does_not_keep_ours_away(self):
        self.existing_project()
        self.write(".git/hooks/pre-push", '#!/bin/sh\ncommand -v git-lfs >/dev/null || exit 2\ngit lfs pre-push "$@"\n')
        self.assertNotIn("yours stays", self.ok(".", *self.basics))
        self.assertIn("harness git-hook pre-push", self.read(".git/hooks/pre-push"))

    def test_shared_hooks_folder_is_not_touched(self):
        self.existing_project()
        shared = self.base / "hooks"
        shared.mkdir()
        self.git("config", "core.hooksPath", str(shared))
        self.assertIn("core.hooksPath", self.ok(".", *self.basics))
        self.assertEqual(list(shared.iterdir()), [])

    def test_a_remote_switches_pushing_on(self):
        self.existing_project()
        self.git("remote", "add", "origin", str(self.base / "remote.git"))
        self.assertIn("will be pushed", self.ok(".", *self.basics))
        self.assertTrue(json.loads(self.read("harness.json"))["push"])

    def test_a_remote_with_another_name_is_not_pushed_to(self):
        self.existing_project()
        self.git("remote", "add", "upstream", str(self.base / "remote.git"))
        for arguments in (["--dry-run"], []):
            output = self.ok(".", *self.basics, *arguments)
            self.assertIn("will push nothing: it uses only a remote named origin, and this repository has upstream", output)
        self.assertFalse(json.loads(self.read("harness.json"))["push"])

    def test_ignored_files_and_another_branch_are_reported(self):
        self.existing_project()
        self.write(".gitignore", ".claude/\n")
        self.git("switch", "--quiet", "-c", "work")
        output = self.ok(".", *self.basics)
        self.assertIn(".gitignore hides", output)
        self.assertIn("keeps its state on main, and this checkout is on work", output)

    def test_dry_run_writes_nothing(self):
        self.existing_project()
        before = self.files()
        output = self.ok(".", *self.basics, "--dry-run")
        self.assertIn("nothing was written", output)
        self.assertIn("your files that get lines: .gitignore, .gitattributes, .claude/settings.json", output)
        self.assertRegex(output, r"new files: .*project/tasks/planned")
        self.assertNotRegex(output, r"new files: .*\.gitignore")
        self.assertIn("The way of working is in `.claude/rules/harness.md`", output)
        self.assertIn("- architect: the sample task", output)
        self.assertIn("CLAUDE.md was there already", output)
        self.assertEqual(self.files(), before)
        self.ok(self.base / "new", *self.basics, "--dry-run")
        self.assertFalse((self.base / "new").exists())

    # Refusals

    def test_refusals_write_nothing(self):
        self.existing_project()
        for extra, reason in ((["--groups", "nonsense"], "not in the catalog"), (["--domains", "cart"], "needs a summary"),
                              (["--domains", "My Cart=Cart"], 'write it as "my-cart"'),
                              (["--exclude", "task-session"], "cannot be excluded"),
                              (["--groups", "ui", "--exclude", "designer"], "ui-developer requires it")):
            self.assertIn(reason, self.refused(".", *self.basics, *extra))
        self.assertIn("skeleton itself", self.refused(SKELETON, *self.basics))
        self.assertIn("lies inside the repository", self.refused("src", *self.basics))
        self.git("worktree", "add", "--quiet", "-b", "other", str(self.base / "other"))
        self.assertIn("is an extra worktree", self.refused(self.base / "other", *self.basics))
        self.write(".claude/settings.json", "{ broken")
        self.assertIn("settings.json is not valid", self.refused(".", *self.basics))

    def test_names_the_harness_needs(self):
        self.existing_project()
        self.write("tasks/build.py", "")
        self.write("harness/index.js", "")
        self.write("project/plan.txt", "mine")
        error = self.refused(".", *self.basics)
        self.assertIn("something else has them: harness, project. ", error)

    def test_second_run_is_refused(self):
        self.ok(self.target, *self.basics, folder=self.base)
        self.assertIn("has the harness already", self.refused(".", *self.basics))

    # Parts

    def test_add_brings_parts_and_their_rows(self):
        self.ok(self.target, *self.basics, folder=self.base)
        output = self.ok(".", "--add", "code,c-style")
        self.assertNotIn("to do by hand", output)
        self.assertNotIn("skill  stop-slop", output)
        text = self.read("CLAUDE.md")
        self.assertIn("| `developer` | implementation | Writes the code and its tests for one task |", text)
        self.assertIn("| `c-style` | Always loaded; any C file |", text)
        self.assertEqual(text.count("| `reviewer` |"), 1)
        self.assertLess(text.index("| `developer` |"), text.index("## Skills and rules"))
        self.assertIn("c-style", json.loads(self.read(".claude/catalog-origin.json")))
        self.assertEqual(self.problems(), [])
        self.assertIn("nothing new to add", self.ok(".", "--add", "c-style"))

    def test_add_without_tables_reports_the_rows(self):
        self.existing_project()
        self.ok(".", *self.basics)
        self.assertIn("| `c-style` | Always loaded; any C file |", self.ok(".", "--add", "c-style"))
        self.assertEqual(self.read("CLAUDE.md"), "# Mine\n")

    def test_parts_only(self):
        self.target.mkdir()
        self.ok(".", "--no-harness", "--include", "scout")
        self.assertTrue((self.target / ".claude/agents/scout.md").is_file())
        self.assertTrue((self.target / ".claude/LICENSE-ai-skeleton-project").is_file())
        self.assertFalse((self.target / ".claude/skills/task-session").exists())
        for path in ("harness", "CLAUDE.md", ".git", "LICENSE"):
            self.assertFalse((self.target / path).exists(), path)


class Catalog(unittest.TestCase):
    def test_the_order_of_files_is_the_same_on_every_system(self):
        with tempfile.TemporaryDirectory() as folder:
            for name in ("a.md", "B.md", "c/D.md", "C.md"):
                path = Path(folder) / name
                path.parent.mkdir(exist_ok=True)
                path.write_text(name, encoding="utf-8")
            names = [path.relative_to(folder).as_posix() for path in bootstrap.files_in(Path(folder))]
        self.assertEqual(names, ["B.md", "C.md", "a.md", "c/D.md"])

    def test_every_file_is_listed_and_every_part_exists(self):
        catalog = SKELETON / "catalog"
        parts = json.loads((catalog / "catalog.json").read_text(encoding="utf-8"))["parts"]
        listed = {part["path"] for part in parts}
        there = {path.relative_to(catalog).as_posix() for path in [*catalog.glob("skills/*"), *catalog.glob("agents/*.md"),
                                                                   *catalog.glob("rules/*.md")]}
        self.assertEqual(listed, there)
        names = {part["id"] for part in parts}
        for part in parts:
            self.assertLessEqual(set(part["requires"]), names, part["id"])

    def test_a_part_that_may_be_missing_is_named_with_an_if(self):
        """Everything but the harness can be left out, so each text has to say what happens without the part it names."""
        catalog = SKELETON / "catalog"
        parts = {part["id"]: part for part in json.loads((catalog / "catalog.json").read_text(encoding="utf-8"))["parts"]}
        always = {name for name, part in parts.items() if "harness" in part["groups"]}
        self.assertEqual(always, {"harness", "category-session", "discovery-session", "task-session", "github"})
        for name in always:
            self.assertLessEqual(set(parts[name]["requires"]), always, name)
        for name, part in parts.items():
            path = catalog / part["path"]
            text = (path / "SKILL.md" if path.is_dir() else path).read_text(encoding="utf-8")
            for place in re.split(r"\n\s*\n|\n(?=\s*(?:[-*|]|\d+\.) )", text):
                named = {other for other in parts if re.search(rf"[`/]{other}(?:\.md)?`", place)}
                missing = named - {name, *part["requires"], *always}
                if missing and not re.search(r"\bif\b", place, re.IGNORECASE):
                    self.fail(f"{name} names {', '.join(missing)} without an if:\n{place}")


if __name__ == "__main__":
    unittest.main()
