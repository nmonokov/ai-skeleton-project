"""The git side of the dashboard: worktrees, branches, recent commits. Only read-only commands run here."""

import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor
from functools import lru_cache
from pathlib import Path

TIMEOUT_SECONDS = 10
MAX_BRANCHES = 60
MAX_COMMITS = 30
MAX_FILES = 200
PARALLEL = 8

_TASK_IN_NAME = re.compile(r"(?:^|[^a-z0-9])(?:task|t)[-_/]?(\d{4})(?!\d)", re.IGNORECASE)


class GitError(Exception):
    pass


def git(cwd, *args):
    """Output of a read-only git command. GitError when it fails, is missing or takes too long."""
    env = {k: v for k, v in os.environ.items() if k not in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")}
    env.update(GIT_OPTIONAL_LOCKS="0", GIT_TERMINAL_PROMPT="0")
    try:
        done = subprocess.run(
            ["git", *args], cwd=str(cwd), env=env, stdin=subprocess.DEVNULL, capture_output=True,
            timeout=TIMEOUT_SECONDS, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    except subprocess.TimeoutExpired:
        raise GitError(f"git {args[0]} took longer than {TIMEOUT_SECONDS} s") from None
    except OSError as error:
        raise GitError(f"git could not run: {error.strerror or error}") from None
    if done.returncode:
        lines = done.stderr.decode("utf-8", "replace").strip().splitlines()
        raise GitError(lines[-1] if lines else f"git {args[0]} failed")
    return done.stdout.decode("utf-8", "replace")


def checkouts(root):
    """Paths of all worktrees, the main checkout first. Only `root` outside a repository."""
    try:
        return [Path(item["worktree"]) for item in _worktree_list(root)]
    except GitError:
        return [Path(root)]


def worktree_of(root, branch):
    """The folder a branch is checked out in, or None."""
    try:
        found = [item["worktree"] for item in _worktree_list(root) if item.get("branch") == f"refs/heads/{branch}"]
    except GitError:
        return None
    return Path(found[0]).resolve() if found else None


def collect(root, tasks=(), main=None):
    """Git state for the page.

    `tasks` are snapshot tasks; their `branch` links a branch to a task. `main` is the configured main branch.
    """
    try:
        items = _worktree_list(root)
        main = _main_branch(root, items, main)
        owners = {task["branch"]: task["id"] for task in tasks if task.get("branch") and task.get("id")}
        branches = _branches(root, main, owners)
    except GitError as error:
        return {"available": False, "error": str(error), "main": None, "worktrees": [], "branches": [], "commits": []}
    by_name = {branch["name"]: branch for branch in branches}
    with ThreadPoolExecutor(PARALLEL) as pool:
        changes = list(pool.map(_uncommitted, [item["worktree"] for item in items]))
    worktrees = []
    for index, (item, (files, error)) in enumerate(zip(items, changes)):
        name = item.get("branch", "").removeprefix("refs/heads/") or None
        branch = by_name.get(name, {})
        worktrees.append({
            "path": item["worktree"],
            "name": Path(item["worktree"]).name,
            "is_main": index == 0,
            "branch": name,
            "head": item.get("HEAD", "")[:8],
            "task": branch.get("task") or _task_of(name, owners),
            "ahead": branch.get("ahead"),
            "behind": branch.get("behind"),
            "uncommitted": files[:MAX_FILES],
            "uncommitted_count": None if error else len(files),
            "error": error,
        })
        if branch:
            branch["worktree"] = worktrees[-1]["name"]
    return {"available": True, "error": None, "main": main, "worktrees": worktrees, "branches": branches,
            "commits": _commits(root, main)}


def _worktree_list(root):
    items = []
    for block in git(root, "worktree", "list", "--porcelain").replace("\r\n", "\n").split("\n\n"):
        item = {}
        for line in block.splitlines():
            key, _, value = line.partition(" ")
            item[key] = value
        if "worktree" in item and "bare" not in item:
            items.append(item)
    return items


def _main_branch(root, worktrees, configured):
    names = git(root, "for-each-ref", "--format=%(refname)", "refs/heads", "refs/remotes/origin/HEAD").split()
    try:
        remote = git(root, "symbolic-ref", "--short", "refs/remotes/origin/HEAD").strip().removeprefix("origin/")
    except GitError:
        remote = None
    current = worktrees[0].get("branch", "").removeprefix("refs/heads/") if worktrees else None
    for name in (configured, remote, "main", "master", current):
        if name and f"refs/heads/{name}" in names:
            return name
    return None


def _branches(root, main, owners):
    fields = "%(refname)%00%(objectname)%00%(committerdate:iso-strict)%00%(subject)"
    output = git(root, "for-each-ref", "--sort=-committerdate", f"--count={MAX_BRANCHES}", f"--format={fields}",
                 "refs/heads")
    rows = [line.split("\0") for line in output.splitlines()]
    rows = [row for row in rows if len(row) == 4]
    try:
        base = git(root, "rev-parse", "--verify", f"refs/heads/{main}").strip() if main else None
    except GitError:
        base = None
    with ThreadPoolExecutor(PARALLEL) as pool:
        distances = list(pool.map(lambda row: _distance(str(root), base, row[1]) if base else (None, None), rows))
    branches = []
    for (refname, sha, date, subject), (ahead, behind) in zip(rows, distances):
        name = refname.removeprefix("refs/heads/")
        branches.append({"name": name, "is_main": name == main, "head": sha[:8], "date": date, "subject": subject,
                         "task": _task_of(name, owners), "ahead": ahead, "behind": behind, "worktree": None})
    return branches


@lru_cache(maxsize=1024)
def _distance(root, base, sha):
    """Commits only in `sha` and only in `base`. Commit names never change meaning, so the answer is cached."""
    try:
        behind, ahead = git(root, "rev-list", "--left-right", "--count", f"{base}...{sha}").split()
        return int(ahead), int(behind)
    except (GitError, ValueError):
        return None, None


def _task_of(branch, owners):
    if not branch:
        return None
    if branch in owners:
        return owners[branch]
    found = _TASK_IN_NAME.search(branch)
    return f"T-{found.group(1)}" if found else None


def _uncommitted(path):
    try:
        entries = git(path, "status", "--porcelain=v1", "-z", "--untracked-files=normal").split("\0")
    except GitError as error:
        return [], str(error)
    files = []
    position = 0
    while position < len(entries):
        entry = entries[position]
        position += 1
        if len(entry) < 4:
            continue
        if "R" in entry[:2] or "C" in entry[:2]:
            position += 1  # A rename is followed by its old name.
        files.append({"status": entry[:2].strip(), "path": entry[3:]})
    return files, None


def _commits(root, main):
    """The newest commits of every local branch together, without those that only bring main into the branch of a task."""
    fields = "%H%x00%an%x00%cI%x00%s%x00%D"
    try:
        output = git(root, "log", "--branches", "--date-order", f"--max-count={MAX_COMMITS}", f"--format={fields}",
                     "--invert-grep", "--grep=^Merge branch .* into ",
                     "--decorate-refs=refs/heads", "--decorate-refs=refs/tags")
    except GitError:
        return []
    commits = []
    for line in output.splitlines():
        parts = line.split("\0")
        if len(parts) == 5:
            commits.append({"hash": parts[0][:8], "author": parts[1], "date": parts[2], "subject": parts[3],
                            "refs": [ref.replace("HEAD -> ", "") for ref in parts[4].split(", ") if ref]})
    return commits
