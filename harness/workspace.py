"""Writing changes: state commits to the main branch, and bringing the main branch into a worktree."""

from pathlib import Path

import config as configuration
import documents
import gitrepo
import registry
import remote
import render
import secretscan
import store
import validate
from errors import HarnessError
from project import Project

ATTEMPTS = 3
LOCK_SECONDS = 2 * (remote.FETCH_SECONDS + remote.PUSH_SECONDS) + remote.LFS_SECONDS  # the holder may be waiting for the network


def main_lock(root):
    return store.lock(registry.folder(root) / "main.lock", timeout=LOCK_SECONDS)


def with_generated(project, change):
    """The change with MASTER.md and CONTENTS.md regenerated, and the project as it will be."""
    after = project.with_change(change)
    for path, text in render.generated(after).items():
        if project.texts.get(path) != text:
            change.writes[path] = text
    return change, project.with_change(change)


def refuse_new_errors(before, after):
    """A command answers for the errors it brings, not for those that were there."""
    known = {(problem.path, problem.message) for problem in validate.errors(before)}
    new = [problem for problem in validate.errors(after) if (problem.path, problem.message) not in known]
    if new:
        raise HarnessError("nothing was written, the result would be invalid:\n"
                           + "\n".join(f"  {problem}" for problem in new))
    secrets = secretscan.in_texts(before.texts, after.texts, after.config)
    if secrets:
        raise HarnessError("nothing was written, this looks like a secret:\n"
                           + "\n".join(f"  {finding}" for finding in secrets), secretscan.FIX)


def apply(root, change):
    root = Path(root)
    for path in change.deletes:
        (root / path).unlink(missing_ok=True)
    for path, text in change.writes.items():
        store.write_text(root / path, text)


def require_main_ready(main_root, paths):
    """The main checkout can take a commit of `paths` without touching anyone's work."""
    branch = gitrepo.current_branch(main_root)
    wanted = configuration.load(main_root)["main_branch"]
    if branch != wanted:
        raise HarnessError(f"the main checkout {main_root} is on {branch or 'a detached commit'}, not on {wanted}",
                           f'git -C "{main_root}" switch {wanted}')
    if gitrepo.merging(main_root):
        raise HarnessError(f"a merge is in progress in {main_root}", "finish it with git commit or git merge --abort")
    dirty = sorted(set(paths) & set(gitrepo.changed_paths(main_root)) - set(documents.GENERATED))
    if dirty:
        quoted = " ".join(f'"{path}"' for path in dirty)
        raise HarnessError(f"uncommitted changes in {main_root} are in the way: {', '.join(dirty)}",
                           f'git -C "{main_root}" add {quoted} && git -C "{main_root}" commit -m "<what changed>" '
                           f"-- {quoted}")


def commit_paths(root, paths, message):
    """Commit exactly these paths. Everything else, staged or not, stays as it is."""
    tracked = set(gitrepo.names(root, "ls-files", "-z", "--", *paths))
    paths = [path for path in paths if path in tracked or (Path(root) / path).exists()]
    gitrepo.run(root, "add", "-A", "--", *paths)
    gitrepo.run(root, "commit", "--no-verify", "--quiet", "-m", message, "--", *paths)


def commit_state(root, build):
    """Commit a state change to the main branch, whatever checkout the command runs in.

    `build(project)` gets the project on the main branch and returns (change, commit message, result). It runs under
    the lock, so IDs and claims it decides on cannot be taken twice. When another computer pushed in the same moment,
    the commit is taken back and built again on the new state. Returns (result, notes for the user).
    """
    main_root = gitrepo.main_checkout(root)
    with main_lock(root):
        for _ in range(ATTEMPTS):
            online, notes = remote.update_main(main_root, configuration.load(main_root))
            project = Project.load(main_root)
            change, message, result = build(project)
            change, after = with_generated(project, change)
            refuse_new_errors(project, after)
            require_main_ready(main_root, change.paths)
            before = gitrepo.output(main_root, "rev-parse", "HEAD")
            _commit_change(main_root, change, message)
            if not online:
                break
            state, more = remote.push_main(main_root, project.config)
            if state != "rejected":
                notes += more
                break
            remote.take_back(main_root, project.config["main_branch"], before)
        else:
            raise HarnessError(f"{remote.NAME} moved {ATTEMPTS} times in a row; nothing was written",
                               "run the command again")
    return result, notes + bring_in(root, project.config["main_branch"])


def _commit_change(main_root, change, message):
    apply(main_root, change)
    try:
        commit_paths(main_root, change.paths, message)
    except HarnessError:
        _restore(main_root, change)
        raise


def _restore(main_root, change):
    tracked = set(gitrepo.names(main_root, "ls-tree", "-r", "-z", "--name-only", "HEAD"))
    old = [path for path in change.paths if path in tracked]
    gitrepo.run(main_root, "reset", "--quiet", "--", *change.paths, check=False)
    if old:
        gitrepo.run(main_root, "checkout", "--quiet", "HEAD", "--", *old, check=False)
    for path in set(change.writes) - tracked:
        (Path(main_root) / path).unlink(missing_ok=True)


def sync(root):
    """Bring main up to date with the remote and into this worktree. Returns (what happened, notes)."""
    config = configuration.load(root)
    main_branch = config["main_branch"]
    in_worktree = not gitrepo.is_main_checkout(root)
    left = gitrepo.changed_paths(root, untracked=False) if in_worktree else []
    if left:
        raise HarnessError(f"uncommitted changes: {', '.join(left[:10])}", "commit them, then python harness sync")
    connected = remote.url(root) is not None
    with main_lock(root):
        # Asked for by name, so it fetches also where harness.json does not let the harness fetch and push on its own.
        online, notes = remote.update_main(root, {**config, "push": connected or config["push"]})
        waiting = online and remote.distance(root, config) != (0, 0)
        if waiting and config["push"]:
            notes += remote.push_main(root, config)[1]
        elif waiting:
            notes.append(f"note: {main_branch} has commits that {remote.NAME} lacks, and push is off in harness.json: push "
                         f"them yourself with git push {remote.NAME} {main_branch}")
    if not in_worktree:
        return (f"{main_branch} is up to date" if online or not connected else
                f"{main_branch} was not compared with {remote.NAME}"), notes
    return (f"merged {main_branch}" if merge_main(root, main_branch) else f"already has {main_branch}"), notes


def bring_in(root, main_branch):
    """After a state commit: merge the main branch into the calling worktree if that is safe."""
    if gitrepo.is_main_checkout(root) or gitrepo.is_ancestor(root, main_branch, "HEAD"):
        return []
    later = f"{main_branch} has a new commit that this worktree does not have yet; run: python harness sync"
    if gitrepo.merging(root) or gitrepo.changed_paths(root, untracked=False):
        return [f"note: {later} once your changes are committed"]
    try:
        merge_main(root, main_branch)
    except HarnessError:
        return [f"note: {later}"]
    return []


def merge_main(root, main_branch):
    """Merge the main branch into this worktree, which must have no uncommitted changes to tracked files.

    Conflicts in generated files are settled by generating them. Any other conflict aborts the merge.
    """
    if gitrepo.is_ancestor(root, main_branch, "HEAD"):
        return False
    if gitrepo.is_ancestor(root, "HEAD", main_branch):
        gitrepo.run(root, "merge", "--quiet", "--ff-only", main_branch)
        return True
    result = gitrepo.run(root, "merge", "--quiet", "--no-ff", "--no-commit", main_branch, check=False)
    if not gitrepo.merging(root):
        raise HarnessError(f"git could not merge {main_branch}:\n{(result.stderr or result.stdout).strip()}")
    conflicts = set(gitrepo.names(root, "diff", "--name-only", "-z", "--diff-filter=U")) - set(documents.GENERATED)
    if conflicts:
        gitrepo.run(root, "merge", "--abort")
        raise HarnessError(f"{main_branch} conflicts with this branch in: {', '.join(sorted(conflicts))}. "
                           "The merge was undone",
                           f"git merge {main_branch}, resolve these files, python harness render, git add, git commit; "
                           "then run the command again")
    write_generated(root)
    gitrepo.run(root, "add", "--", *documents.GENERATED)
    gitrepo.run(root, "commit", "--no-verify", "--quiet", "--no-edit")
    return True


def write_generated(root):
    """Returns the paths that changed."""
    project = Project.load(root)
    changed = {path: text for path, text in render.generated(project).items() if project.texts.get(path) != text}
    for path, text in changed.items():
        store.write_text(Path(root) / path, text)
    return sorted(changed)
