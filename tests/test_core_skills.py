"""The checker of skills. Every defect has its own case; two unusual but valid headers pass."""

import tempfile
import unittest
from pathlib import Path

import test_core_support as support  # sets the path to harness/
import skillcheck

HEADER = "---\nname: {name}\ndescription: Does a thing\n---\n"
BROKEN = {
    "no-header": ("# Text", "no header"),
    "open-header": ("---\nname: open-header\ndescription: x\n", "no closing"),
    "no-description": ("---\nname: no-description\n---\ntext", "no description"),
    "bad-yaml": ("---\nname: bad-yaml\ndescription: use when: a thing\n---\ntext", "in quotes"),
    "dead-link": (HEADER + "[a](missing.md)\n", "missing.md"),
    "dead-script": (HEADER + "Run `python scripts/gone.py x`\n", "scripts/gone.py"),
    "dead-tool": (HEADER + "Run `tools/gone.py`\n", "tools/gone.py"),
    "dead-command": (HEADER + "```bash\npython tools/gone.py --all\n```\n", "tools/gone.py"),
    "nothing": (HEADER, "nothing follows"),
}
DISORDER = {
    "wrong-name": ("---\nname: Other_Name\ndescription: x\n---\ntext", "small letters"),
    "other-name": ("---\nname: another\ndescription: x\n---\ntext", "differs from the folder"),
    "long-description": ("---\nname: long-description\ndescription: " + "word " * 300 + "\n---\ntext", "1024"),
    "no-contents": (HEADER + "line\n" * 120, "Contents"),
    "too-long": (HEADER + "## Contents\n" + "line\n" * 600, "500"),
}
VALID = {
    "folded": "---\nname: folded\ndescription: >-\n  Does: a thing\n  # and more\n---\ntext\n",
    "mentions": HEADER.format(name="mentions") + "Commit named paths: `git add src/cart.py`. Run `npm test`, `python -m x.py`.\n",
    "quoted": '---\nname: quoted\ndescription: "Says \\"hi\\": ok"\n---\ntext\n',
}


class Skill(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.base = Path(folder.name)

    def found(self, name, text):
        (self.base / name).mkdir()
        (self.base / name / "SKILL.md").write_text(text.replace("{name}", name), encoding="utf-8")
        return skillcheck.check(self.base / name)

    def test_defects(self):
        for broken, cases in ((True, BROKEN), (False, DISORDER)):
            for name, (text, part) in cases.items():
                with self.subTest(name):
                    found = self.found(name, text)
                    self.assertEqual([(part in item.message, item.broken) for item in found], [(True, broken)], found)

    def test_valid_headers(self):
        for name, text in VALID.items():
            self.assertEqual(self.found(name, text), [], name)

    def test_scripts_and_links_between_references(self):
        folder = self.base / "deep"
        (folder / "scripts").mkdir(parents=True)
        (folder / "SKILL.md").write_text(HEADER.format(name="deep") + "[a](a.md) [b](b.md) `scripts/run.py`\n", encoding="utf-8")
        (folder / "a.md").write_text("[b](b.md)\n", encoding="utf-8")
        (folder / "b.md").write_text("text\n", encoding="utf-8")
        (folder / "scripts/run.py").write_text("import json\nimport yaml\n", encoding="utf-8")
        messages = [item.message for item in skillcheck.check(folder)]
        (folder / "b.md").write_text("[gone](gone.md)\n", encoding="utf-8")
        self.assertIn(("b.md", "link to missing file 'gone.md'", True),
                      [(item.file, item.message, item.broken) for item in skillcheck.check(folder)])
        self.assertEqual(len(messages), 2, messages)
        self.assertIn("one level deep", messages[0])
        self.assertIn("pip install pyyaml", messages[1])


class InProject(support.ProjectTest):
    def test_check_reports_broken_skills_as_errors_and_disorder_as_warnings(self):
        for name, (text, _) in (("no-description", BROKEN["no-description"]), ("no-contents", DISORDER["no-contents"])):
            self.write(self.root, f".claude/skills/{name}/SKILL.md", text.replace("{name}", name))
        code, output = self.run_cli(self.root, "check")[:2]
        self.assertEqual(code, 1)
        self.assertIn("error: .claude/skills/no-description/SKILL.md: the header has no description", output)
        self.assertIn("warning: .claude/skills/no-contents/SKILL.md: ", output)
        self.assertIn("1 errors, 1 warnings", output)
        self.write(self.root, ".claude/skills/nameless/notes.md", "x")
        self.write(self.root, "tools/run.py", "")  # a script of the project
        self.write(self.root, ".claude/skills/runs/SKILL.md", HEADER.format(name="runs") + "Run `python tools/run.py`\n")
        output = self.run_cli(self.root, "check")[1]
        self.assertIn("error: .claude/skills/nameless/SKILL.md: is missing", output)
        self.assertIn("2 errors, 1 warnings", output)


if __name__ == "__main__":
    unittest.main()
