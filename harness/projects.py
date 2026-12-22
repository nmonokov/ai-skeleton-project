"""The projects of this computer that use the harness, so that one dashboard can show them all.

The list is in ~/.harness and not in AppData, because the Claude desktop app shows its sessions a private AppData.
"""

import hashlib
import json
import os
from pathlib import Path

import config
import documents
import gitrepo
import store

LOCK_SECONDS = 3  # a hook waits for this


def home():
    return Path(os.environ.get("HARNESS_HOME") or Path.home() / ".harness")


def main_folder(root):
    """The real path of the main checkout, also when `root` is a worktree."""
    return Path(os.path.realpath(root if gitrepo.is_main_checkout(root) else gitrepo.main_checkout(root)))


def identifier(folder):
    """Stays the same for the same folder; the readable part is for people."""
    digest = hashlib.sha256(os.path.normcase(str(folder)).encode("utf-8", "surrogatepass")).hexdigest()[:8]
    return f"{documents.slugify(Path(folder).name) or 'project'}-{digest}"


def register(root):
    """Put the project on the list. Returns its ID, or None when that failed: a hook must go on either way."""
    try:
        folder = main_folder(root)
        name = identifier(folder)
        if name in _entries():
            return name
        path = home() / "projects.json"
        with store.lock(home() / "projects.lock", timeout=LOCK_SECONDS):
            # Another process may have added a project meanwhile. A list that cannot be read is not replaced.
            entries = _parse(path.read_text(encoding="utf-8")) if path.exists() else {}
            store.write_json(path, {"projects": {**entries, name: str(folder)}})
        return name
    except Exception:
        return None


def known():
    """{ID: folder} of the projects that exist now, in the order they were added."""
    return {name: Path(folder) for name, folder in _entries().items() if _usable(folder)}


def find(name):
    """The folder of the project with this ID, or None."""
    folder = _entries().get(name)
    return Path(folder) if folder and _usable(folder) else None


def _usable(folder):
    try:
        return (Path(folder) / config.FILE_NAME).is_file()
    except (OSError, ValueError):
        return False


def _entries():
    return _checked(store.read_json(home() / "projects.json", {}))


def _parse(text):
    try:
        return _checked(json.loads(text))
    except ValueError:
        return {}


def _checked(value):
    entries = value.get("projects") if isinstance(value, dict) else None
    if not isinstance(entries, dict):
        return {}
    return {name: folder for name, folder in entries.items() if isinstance(folder, str) and os.path.isabs(folder)}
