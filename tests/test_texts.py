"""README and the design name the commands, limits, parts and folders that exist. The rest of a text a person checks."""

import json
import re
import unittest
from pathlib import Path

import test_core_support  # noqa: F401  puts the harness on the path
import cli
import config
import documents

ROOT = Path(__file__).resolve().parent.parent
DESIGN = (ROOT / "docs/design.md").read_text(encoding="utf-8")
README = (ROOT / "README.md").read_text(encoding="utf-8")
CALLED_BY_PROGRAMS = {"hook", "git-hook"}


def commands(parser):
    """{command: names of its actions}"""
    def choices(of):
        return next((action.choices for action in of._actions if hasattr(action.choices, "items")), {})
    return {name: set(choices(sub)) for name, sub in choices(parser).items()}


class Texts(unittest.TestCase):
    def setUp(self):
        self.commands = commands(cli._parser())

    def test_design_names_every_command(self):
        table = DESIGN.split("## 7. Harness commands")[1].split("###")[0]
        for name, actions in self.commands.items():
            if name not in CALLED_BY_PROGRAMS:
                for word in {name, *actions}:
                    self.assertRegex(table, rf"(?<![\w-]){re.escape(word)}(?![\w-])", name)

    def test_named_commands_exist(self):
        for text in (README, DESIGN, *(path.read_text(encoding="utf-8") for path in (
                ROOT / "ADOPT.md", *(ROOT / "catalog").rglob("*.md")))):
            for name, action in re.findall(r"python harness ([a-z][a-z-]*)(?: ([a-z]+))?", text):
                self.assertIn(name, self.commands)
                if self.commands[name] and action:
                    self.assertIn(action, self.commands[name], name)

    def test_design_names_every_part(self):
        for part in json.loads((ROOT / "catalog/catalog.json").read_text(encoding="utf-8"))["parts"]:
            self.assertIn(f"`{part['id']}`", DESIGN)

    def test_limits(self):
        limits, context = config.DEFAULTS["limits"], config.DEFAULTS["context"]
        for text in (f"**Task** ({limits['task_lines']} lines", f"**Issue** ({limits['issue_lines']} lines",
                     f"**Discovery document** ({limits['discovery_lines']} lines",
                     f"**Knowledge page** ({limits['knowledge_lines']} lines", f"| Goal | {limits['goal_lines']} lines",
                     f"| Context | {limits['context_links']} links", f"| Steps | {limits['steps']} checkboxes",
                     f"| Acceptance | {limits['acceptance']} ", f"| Progress | {limits['progress_lines']} lines",
                     f"| Result | {limits['result_lines']} lines",
                     f"warning at {context['warn_share']:.0%}".replace("%", " %"),
                     f"hand-off at {context['handoff_share']:.0%}".replace("%", " %")):
            self.assertIn(text, DESIGN)
        self.assertIn(f"{context['handoff_share']:.0%}".replace("%", " %"), README)

    def test_layout(self):
        for name, text in (("README", README), ("design", DESIGN)):
            tree = next(block for block in re.findall(r"```(?:text)?\n(.*?)```", text, re.S) if "harness.json" in block)
            for word in (f"{documents.FOLDER}/", "MASTER.md", *(f"{folder}/" for folder in (
                    "tasks", "issues", "knowledge", "discovery", *documents.TASK_FOLDERS, *documents.ISSUE_FOLDERS))):
                self.assertIn(word, tree, name)

    def test_design_points_to_sections_that_exist(self):
        existing = set(re.findall(r"^## (\d+)\.", DESIGN, re.M))
        self.assertLessEqual(set(re.findall(r"section (\d+)", DESIGN)), existing)


if __name__ == "__main__":
    unittest.main()
