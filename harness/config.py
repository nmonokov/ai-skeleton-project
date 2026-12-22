"""harness.json: finding it, reading it, filling in defaults."""

import copy
import json
import os
from pathlib import Path

from errors import HarnessError

FILE_NAME = "harness.json"
DEFAULTS = {
    "name": "",
    "language": "English",
    "main_branch": "main",
    "push": False,
    "domains": {},
    "categories": [
        {"name": "Discovery", "kind": "discovery", "parent": None},
        {"name": "Ideas", "kind": "discovery", "parent": None},
        {"name": "Tasks", "kind": "implementation", "parent": None},
    ],
    "checks": [],
    "limits": {
        "task_lines": 120,
        "goal_lines": 5,
        "context_links": 10,
        "details_lines": 40,
        "steps": 7,
        "acceptance": 7,
        "progress_lines": 25,
        "result_lines": 15,
        "issue_lines": 40,
        "discovery_lines": 400,
        "knowledge_lines": 150,
        "copied_words": 12,
        "abandoned_hours": 12,
        "recently_done": 10,
    },
    "markdown_allowed": ["README.md", "CLAUDE.md", "CHANGELOG.md", ".claude/**", ".github/**", "docs/**"],
    "secrets_allowed": [],
    "context": {"warn_share": 0.65, "handoff_share": 0.75, "window": 200000},
    "date_format": "%d.%m.%Y",
}
CATEGORY_KINDS = ("discovery", "implementation")


def find_root(start):
    """The nearest folder at or above `start` that holds harness.json, or None."""
    folder = Path(os.path.abspath(start))
    for candidate in (folder, *folder.parents):
        if (candidate / FILE_NAME).is_file():
            return candidate
    return None


def require_root(start):
    root = find_root(start)
    if root is None:
        raise HarnessError(f"no {FILE_NAME} in {start} or above it", "run the command inside a project of the harness")
    return root


def load(root):
    try:
        text = (Path(root) / FILE_NAME).read_text(encoding="utf-8-sig")
    except OSError as error:
        raise HarnessError(f"{FILE_NAME} cannot be read: {error}") from None
    return parse(text)


def parse(text):
    try:
        given = json.loads(text)
    except ValueError as error:
        raise HarnessError(f"{FILE_NAME} is not valid JSON: {error}", f"correct {FILE_NAME}") from None
    if not isinstance(given, dict):
        raise HarnessError(f"{FILE_NAME} must hold a JSON object", f"correct {FILE_NAME}")
    result = copy.deepcopy(DEFAULTS)
    for key, value in given.items():
        default = DEFAULTS.get(key)
        if default is not None and not _same_type(value, default):
            raise HarnessError(f'{FILE_NAME}: "{key}" must be of type {type(default).__name__}', f"correct {FILE_NAME}")
        if key in ("limits", "context"):
            result[key].update(value)
        else:
            result[key] = value
    for category in result["categories"]:
        if not isinstance(category, dict) or not category.get("name") or category.get("kind") not in CATEGORY_KINDS:
            kinds = " or ".join(CATEGORY_KINDS)
            raise HarnessError(f'{FILE_NAME}: a category needs "name" and "kind" ({kinds}): {category}',
                               f"correct {FILE_NAME}")
        category.setdefault("parent", None)
    for entry in result["secrets_allowed"]:
        if not isinstance(entry, dict) or not all(entry.get(key) for key in ("path", "kind", "reason")):
            raise HarnessError(f'{FILE_NAME}: an entry of "secrets_allowed" needs "path", "kind" and "reason": {entry}',
                               f"correct {FILE_NAME}")
    return result


def _same_type(value, default):
    return isinstance(value, type(default))


def task_category(config):
    """The name of the category that carries out tasks."""
    names = [category["name"] for category in config["categories"] if category["kind"] == "implementation"]
    return names[0] if names else "Tasks"


def works_freely(config, entry):
    """Whether a session belongs to a category other than the one of the tasks, and holds no task itself."""
    kinds = {category["name"]: category["kind"] for category in config["categories"]}
    return not entry["task"] and kinds.get(entry["category"]) == "discovery"


def find_category(config, name):
    for category in config["categories"]:
        if category["name"].lower() == name.lower():
            return category
    names = ", ".join(category["name"] for category in config["categories"])
    raise HarnessError(f'no category "{name}"; there are: {names}', f'python harness category add "{name}"')
