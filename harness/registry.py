"""Live data of the sessions, in the git folder all worktrees share: who runs, on what, which files, which messages.

Each session is one JSON file, because hooks of several sessions write at the same time.
"""

import os
from contextlib import contextmanager
from datetime import datetime, timedelta
from pathlib import Path

import documents
import gitrepo
import store

PUBLIC = ("number", "title", "category", "task", "claude_session_id", "host_session_id", "branch", "worktree", "started",
          "last_seen", "context_share", "state", "files")
RUNNING = ("opened", "active")
KEPT_MESSAGES = 500


def folder(root):
    return gitrepo.require_shared_folder(root) / "harness"


def _path(root, key):
    return folder(root) / "sessions" / f"{key}.json"


def entries(root):
    if gitrepo.shared_folder(root) is None:
        return []
    found = [store.read_json(path, None) for path in sorted((folder(root) / "sessions").glob("*.json"))]
    return [entry for entry in found if entry]


def public_sessions(root):
    return [{key: entry.get(key) for key in PUBLIC} for entry in sorted(entries(root), key=lambda e: e["started"])]


def get(root, key):
    return store.read_json(_path(root, key), None)


@contextmanager
def _locked(root):
    with store.lock(folder(root) / "registry.lock"):
        yield


def new_entry(key, title, **values):
    moment = store.now()
    return {"key": key, "number": None, "title": title, "category": None, "task": None, "document": None,
            "claude_session_id": None, "host_session_id": None, "branch": None, "worktree": None, "started": moment,
            "last_seen": moment, "context_share": None, "context_window_size": None, "context_reported": 0,
            "state": "active", "files": [], "warned": [], "prompt": None, "leads": None, "note": None,
            "successor": None, **values}


def create_numbered(root, build):
    """Store build(existing entries), so that two sessions cannot take one number."""
    with _locked(root):
        entry = build(entries(root))
        store.write_json(_path(root, entry["key"]), entry)
    return entry


def update(root, key, **values):
    with _locked(root):
        entry = get(root, key)
        if entry:
            entry.update(values)
            store.write_json(_path(root, key), entry)
    return entry


def remove(root, key):
    """Forget a session that never started, so that its number is free again."""
    with _locked(root):
        _path(root, key).unlink(missing_ok=True)


def add_files(root, key, paths):
    with _locked(root):
        entry = get(root, key)
        new = [path for path in paths if entry and path not in entry["files"]]
        if new:
            entry["files"] += new
            store.write_json(_path(root, key), entry)


def of_claude_session(root, claude_session_id):
    """The entry of a running Claude session, without marking it as seen."""
    return next((entry for entry in entries(root) if claude_session_id
                 and entry["claude_session_id"] == claude_session_id), None)


def identify(root, claude_session_id=None, title=None, task=None, key=None, create=False, moved=True):
    """The entry of the calling session, marked as seen now.

    `claude_session_id` comes from a hook; a command run by Claude finds it in the environment. `key` or `task` link
    the running session to the entry `session open` made for it. Without an id, in a plain terminal, a linked worktree
    stands for its session. `moved` is False when the caller may stand in another checkout than its session.
    """
    claude_session_id = claude_session_id or os.environ.get("CLAUDE_CODE_SESSION_ID")
    in_worktree = not gitrepo.is_main_checkout(root)
    with _locked(root):
        everything = entries(root)
        known = _known(everything, root, claude_session_id, in_worktree)
        opened = next((entry for entry in everything if not entry["claude_session_id"] and entry["state"] in RUNNING
                       and (entry["key"] == key or (task and entry["task"] == task))), None)
        entry = known
        if opened and (known is None or known["number"] is None):
            entry = opened
            if known and known["key"] != opened["key"]:
                entry["files"] = sorted({*known["files"], *opened["files"]})
                _path(root, known["key"]).unlink(missing_ok=True)
        if entry is None:
            if not create:
                return None
            identifier = claude_session_id or documents.slugify(gitrepo.current_branch(root) or "terminal")
            entry = new_entry(f"session-{identifier}", title or gitrepo.current_branch(root) or "Terminal")
        elif entry["state"] == "opened":
            entry["state"] = "active"
        entry["claude_session_id"] = claude_session_id or entry["claude_session_id"]
        entry["host_session_id"] = os.environ.get("CLAUDE_CODE_HOST_SESSION_ID") or entry["host_session_id"]
        if moved or not entry["worktree"]:
            entry.update(branch=gitrepo.current_branch(root), worktree=str(root))
        entry["last_seen"] = store.now()
        store.write_json(_path(root, entry["key"]), entry)
    return entry


def _known(everything, root, claude_session_id, in_worktree):
    if claude_session_id:
        return next((entry for entry in everything if entry["claude_session_id"] == claude_session_id), None)
    here = [entry for entry in everything if in_worktree and entry["worktree"]
            and Path(entry["worktree"]) == Path(root) and entry["state"] in RUNNING]
    return max(here, key=lambda entry: entry["last_seen"], default=None)


def leads(entry):
    """Whether this is the main session or a category session: it has neither a number nor an unfinished task."""
    return entry["number"] is None and (not entry["task"] or entry["state"] == "finished")


def is_recent(entry, hours):
    return datetime.fromisoformat(entry["last_seen"]) > datetime.now().astimezone() - timedelta(hours=hours)


def running(root, hours):
    """Entries of sessions that have not ended and were seen lately."""
    return [entry for entry in entries(root) if entry["state"] in RUNNING and is_recent(entry, hours)]


# Messages

def messages(root):
    if gitrepo.shared_folder(root) is None:
        return []
    return store.read_json(folder(root) / "messages.json", [])


def send(root, sender, receivers, text):
    """Leave `text` in the inbox of each receiver, given by session key."""
    if not receivers:
        return
    with _locked(root):
        everything = messages(root)
        everything += [{"from": sender, "to": key, "text": text, "created": store.now(), "delivered": None}
                       for key in receivers]
        store.write_json(folder(root) / "messages.json", everything[-KEPT_MESSAGES:])


def receive(root, key):
    """Texts waiting for this session. They are delivered once."""
    if not any(message["to"] == key and not message["delivered"] for message in messages(root)):
        return []
    with _locked(root):
        everything = messages(root)
        waiting = [message for message in everything if message["to"] == key and not message["delivered"]]
        for message in waiting:
            message["delivered"] = store.now()
        store.write_json(folder(root) / "messages.json", everything)
    return [message["text"] for message in waiting]
