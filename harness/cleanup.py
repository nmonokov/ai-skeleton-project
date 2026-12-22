"""Finished branches and worktrees: finds them, removes what is certainly no longer needed.

Nothing is ever removed by force. Git itself refuses once more if a branch is not merged or a worktree has changes.
"""

import re
from datetime import datetime, timedelta
from pathlib import Path

import config as configuration
import gitrepo
import registry
import workspace
from project import Project
from secretscan import ENV_NAME


def survey(root):
    """{"remove": [...], "keep": [...]}, each item {"branch", "worktree", "reason"}."""
    main_root = gitrepo.main_checkout(root)
    config = configuration.load(main_root)
    main_branch = config["main_branch"]
    trees = [tree for tree in _worktrees(main_root)[1:]]
    checked_out = {tree["branch"] for tree in trees}
    branches = gitrepo.output(main_root, "for-each-ref", "--format=%(refname:short)", "refs/heads").splitlines()
    items = [{"branch": tree["branch"], "worktree": str(tree["path"]), "tree": tree} for tree in trees]
    items += [{"branch": branch, "worktree": None, "tree": None} for branch in branches
              if branch != main_branch and branch not in checked_out
              and branch != gitrepo.current_branch(main_root)]
    tasks = {task.get("branch"): task.get("id")
             for task in Project.load(main_root).of_kind("task", "in-progress", "blocked") if task.get("branch")}
    entries = registry.entries(main_root)
    hours = config["limits"]["abandoned_hours"]
    result = {"remove": [], "keep": []}
    for item in items:
        tree = item.pop("tree")
        reason = _in_use(item, tasks, entries, hours) or _unfinished(main_root, main_branch, item, tree)
        if tree and not reason:
            reason = _worktree_reason(Path(root), tree, entries, hours)
        result["keep" if reason else "remove"].append({**item, "reason": reason or f"merged into {main_branch}"})
    return result


def _worktrees(root):
    """gitrepo.worktrees with the commit and whether git holds a lock on the worktree."""
    trees = gitrepo.worktrees(root)
    blocks = gitrepo.output(root, "worktree", "list", "--porcelain").split("\n\n")
    for tree, block in zip(trees, blocks):
        head = re.search(r"^HEAD (\w+)$", block, re.M)
        tree["commit"] = head.group(1) if head else None
        tree["locked"] = re.search(r"^locked", block, re.M) is not None
    return trees


def _in_use(item, tasks, entries, hours):
    if item["branch"] in tasks:
        return f"{tasks[item['branch']]} is worked on there"
    for entry in entries:
        same = item["branch"] and entry["branch"] == item["branch"] \
            or item["worktree"] and entry["worktree"] and Path(entry["worktree"]) == Path(item["worktree"])
        if same and entry["state"] in registry.RUNNING and registry.is_recent(entry, hours):
            return f'the session "{entry["title"]}" uses it'
    return None


def _unfinished(root, main_branch, item, tree):
    commit = f"refs/heads/{item['branch']}" if item["branch"] else tree["commit"]
    if commit is None or not gitrepo.is_ancestor(root, commit, main_branch):
        count = gitrepo.output(root, "rev-list", "--count", f"{main_branch}..{commit}") if commit else "unknown"
        return f"{count} commits are not in {main_branch}"
    return None


def _worktree_reason(here, tree, entries, hours):
    """Why a worktree with a merged branch has to stay, or None."""
    path = tree["path"]
    if tree["locked"]:
        return "git holds a lock on the worktree"
    if not path.exists():
        return None
    if path == here:
        return "this command runs in it; run it from the main checkout"
    left = gitrepo.changed_paths(path)
    if left:
        return f"uncommitted files: {', '.join(left[:5])}"
    # Git deletes ignored files together with the worktree. Build output may go, local settings may not.
    ignored = gitrepo.names(path, "ls-files", "-z", "--others", "--ignored", "--exclude-standard", "--directory")
    settings = [name for name in ignored if ENV_NAME.fullmatch(name)]
    if settings:
        return f"it holds ignored files that exist nowhere else: {', '.join(settings[:5])}"
    # A worktree just made for a session or an agent looks merged, too, until its first commit.
    ended = any(entry["state"] not in registry.RUNNING and entry["worktree"] and Path(entry["worktree"]) == path
                for entry in entries)
    if not ended and _last_use(path) > datetime.now() - timedelta(hours=hours):
        return f"used in the last {hours} hours by something the harness does not know"
    return None


def _last_use(path):
    folder = gitrepo.git_folder(path)
    files = [folder / "HEAD", folder / "index", folder / "logs" / "HEAD"] if folder else []
    return max((datetime.fromtimestamp(file.stat().st_mtime) for file in files if file.exists()), default=datetime.min)


def apply(root):
    """Remove what the survey calls finished. Returns the survey, with failures moved to "keep"."""
    main_root = gitrepo.main_checkout(root)
    with workspace.main_lock(root):  # no task is claimed on a branch while it goes away
        result = survey(root)
        removed = []
        for item in result["remove"]:
            failure = _remove(main_root, item)
            if failure:
                result["keep"].append({**item, "reason": failure})
            else:
                removed.append(item)
    return {"remove": removed, "keep": result["keep"]}


def _remove(main_root, item):
    steps = [("worktree", "remove", item["worktree"])] if item["worktree"] else []
    steps += [("branch", "-d", item["branch"])] if item["branch"] else []
    for step in steps:
        done = gitrepo.run(main_root, *step, check=False)
        if done.returncode:
            return f"git {' '.join(step[:2])} refused: {done.stderr.strip().splitlines()[0]}"
    return None
