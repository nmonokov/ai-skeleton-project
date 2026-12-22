"""The list of projects of a computer, and who adds to it."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path
from unittest import mock

from test_core_support import HARNESS, ProjectTest  # first: it puts the harness on the path

import projects

REGISTER = "import sys; sys.path.insert(0, sys.argv[1]); import projects; projects.register(sys.argv[2])"


class ProjectsTest(ProjectTest):
    def setUp(self):
        super().setUp()
        self.home = self.base / "harness home"
        patch = mock.patch.dict(os.environ, {"HARNESS_HOME": str(self.home)})
        patch.start()
        self.addCleanup(patch.stop)

    def project(self, name):
        self.write(self.base / name, "harness.json", "{}")
        return self.base / name

    def test_a_worktree_registers_its_main_checkout(self):
        tree = self.worktree("feature")
        name = projects.register(tree)
        self.assertEqual(projects.known(), {name: self.root})
        self.assertEqual(projects.register(self.root), name)
        self.assertEqual(projects.find(name), self.root)

    def test_order_and_names(self):
        first, second = projects.register(self.project("b")), projects.register(self.project("a"))
        self.assertEqual(list(projects.known()), [first, second])
        self.assertRegex(first, r"^b-[0-9a-f]{8}$")
        self.write(self.base / "elsewhere" / "b", "harness.json", "{}")
        self.assertNotEqual(projects.register(self.base / "elsewhere" / "b"), first)

    def test_missing_projects_are_not_shown_but_kept(self):
        name = projects.register(self.project("gone"))
        (self.base / "gone" / "harness.json").unlink()
        self.assertEqual((projects.known(), projects.find(name)), ({}, None))
        projects.register(self.project("other"))
        self.project("gone")
        self.assertIn(name, projects.known())

    def test_parallel_writers_lose_nothing(self):
        folders = [self.project(f"p{number}") for number in range(8)]
        running = [subprocess.Popen([sys.executable, "-c", REGISTER, str(HARNESS), str(folder)]) for folder in folders]
        self.assertEqual([process.wait(30) for process in running], [0] * len(folders))
        self.assertEqual(set(projects.known().values()), set(folders))

    def test_a_damaged_list_is_not_trusted(self):
        self.home.mkdir()
        for text in ("{broken", "[]", '{"projects": [1]}', '{"projects": {"a": 5, "b": "relative/path"}}'):
            (self.home / "projects.json").write_text(text, encoding="utf-8")
            self.assertEqual(projects.known(), {}, text)
        self.assertIsNotNone(projects.register(self.root))
        self.assertEqual(list(projects.known().values()), [self.root])

    def test_a_failure_is_quiet(self):
        self.home.write_text("a file where the folder should be", encoding="utf-8")
        self.assertIsNone(projects.register(self.root))
        self.assertIn("harness", self.context(self.hook("SessionStart", self.root)))

    def context(self, answer):
        return answer["hookSpecificOutput"]["additionalContext"]

    def test_a_session_start_registers_the_project(self):
        self.hook("SessionStart", self.worktree("feature"))
        self.assertEqual(list(projects.known().values()), [self.root])
        saved = json.loads((self.home / "projects.json").read_text(encoding="utf-8"))
        self.assertEqual(list(saved["projects"].values()), [str(self.root)])

    def test_serve_registers_the_project(self):
        with mock.patch("dashboard.serve", return_value=0) as serve:
            self.ok(self.root, "serve")
            self.ok(self.root, "serve", "--no-browser")
        self.assertEqual([call.kwargs["browser"] for call in serve.call_args_list], [True, False])
        self.assertEqual(list(projects.known().values()), [self.root])

    def test_the_default_folder(self):
        with mock.patch.dict(os.environ):
            del os.environ["HARNESS_HOME"]
            self.assertEqual(projects.home(), Path.home() / ".harness")


if __name__ == "__main__":
    unittest.main()
