"""The example project is valid under the current harness and carries the current catalog parts."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SKELETON = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SKELETON))
import bootstrap  # noqa: E402

EXAMPLE = SKELETON / "example"
CACHE = shutil.ignore_patterns("__pycache__")


def files(path):
    found = [path] if path.is_file() else [item for item in path.rglob("*") if item.is_file()]
    return {item.name if item == path else item.relative_to(path).as_posix():
            item.read_bytes().replace(b"\r\n", b"\n") for item in found}


class Example(unittest.TestCase):
    def test_check_and_tests_pass(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            root = Path(folder) / "shop"
            shutil.copytree(EXAMPLE, root, ignore=CACHE)
            shutil.copytree(SKELETON / "harness", root / "harness", ignore=CACHE)
            environment = {key: value for key, value in os.environ.items() if not key.startswith(("GIT_", "CLAUDE"))}
            environment.update(HARNESS_HOME=str(Path(folder) / "home"), CI="true")  # a copy without git hooks
            subprocess.run(["git", "init", "--quiet", "-b", "main"], cwd=root, check=True, env=environment)
            config = json.loads((root / "harness.json").read_text(encoding="utf-8"))
            for command in ([sys.executable, "harness", "check", "--json"],
                            [sys.executable, *config["checks"][0].split()[1:]]):
                done = subprocess.run(command, cwd=root, capture_output=True, text=True, encoding="utf-8", env=environment)
                self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
                if "check" in command:  # the checksums belong to an installed harness
                    self.assertEqual([entry for entry in json.loads(done.stdout) if "checksums" not in entry["path"]], [])

    def test_every_status_is_shown(self):
        for folder in ("tasks/planned", "tasks/in-progress", "tasks/blocked", "tasks/completed", "tasks/canceled",
                       "issues/open", "issues/closed"):
            self.assertTrue(list((EXAMPLE / "project" / folder).glob("*.md")), folder)
        self.assertFalse((EXAMPLE / "harness").exists())

    def test_every_part_names_the_current_version(self):
        """A part fitted to the example cannot be compared by its text, so the recorded version has to be the current one."""
        catalog = {part["id"]: part for part in
                   json.loads((SKELETON / "catalog/catalog.json").read_text(encoding="utf-8"))["parts"]}
        origin = json.loads((EXAMPLE / ".claude/catalog-origin.json").read_text(encoding="utf-8"))
        old = [name for name, entry in origin.items()
               if entry["version"] != bootstrap.digest(SKELETON / "catalog" / catalog[name]["path"])]
        self.assertEqual(old, [], "bring the change over to example/, then write the new version into catalog-origin.json")

    def test_parts_without_a_place_to_adapt_are_current(self):
        """A part changed in the catalog is copied here again."""
        catalog = {part["id"]: part for part in
                   json.loads((SKELETON / "catalog/catalog.json").read_text(encoding="utf-8"))["parts"]}
        origin = json.loads((EXAMPLE / ".claude/catalog-origin.json").read_text(encoding="utf-8"))
        self.assertLessEqual({name for name, part in catalog.items() if "harness" in part["groups"]}, set(origin))
        for name, entry in origin.items():
            source = files(SKELETON / "catalog" / catalog[name]["path"])
            if not catalog[name].get("rewrite") and not any(b"ADAPT: " in text for text in source.values()):
                self.assertEqual(files(EXAMPLE / entry["path"]), source, name)


if __name__ == "__main__":
    unittest.main()
