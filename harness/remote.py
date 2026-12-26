"""The main branch on the remote: fetched before the harness builds on it, pushed after.

A remote that does not answer is a warning and work goes on; the commits wait for the next push. Two histories that
went apart are an error, because a claim or an ID would then be decided twice.
"""

import documents
import gitrepo
import secretscan
from errors import HarnessError

NAME = "origin"
FETCH_SECONDS = 20
PUSH_SECONDS = 60
LFS_SECONDS = 120
LFS_MISSING = ("the project keeps files in Git LFS, and the program git-lfs is missing; install it from https://git-lfs.com "
               "and run: git lfs install")


def url(root):
    """The address of the remote, or None."""
    return gitrepo.run(root, "remote", "get-url", NAME, check=False).stdout.strip() or None


def tracking(config):
    return f"refs/remotes/{NAME}/{config['main_branch']}"


def fetch(root, config):
    """Update what is known of the remote main branch. Returns the reason of a failure, or None."""
    branch = config["main_branch"]
    result = gitrepo.run(root, "fetch", "--quiet", NAME, f"+refs/heads/{branch}:{tracking(config)}", check=False,
                         timeout=FETCH_SECONDS)
    if result.returncode == 0 or "couldn't find remote ref" in result.stderr:  # the latter: nothing pushed yet
        return None
    return last_line(result.stderr)


def last_line(text):
    lines = [line for line in text.strip().splitlines() if line.strip()]
    fatal = [line for line in lines if line.startswith(("fatal:", "error:", "ERROR:", "no answer"))]
    return (fatal or lines or ["unknown reason"])[0]


def distance(root, config):
    """(commits only here, commits only on the remote) as of the last fetch, or None when the remote has no main."""
    if gitrepo.run(root, "rev-parse", "--verify", "--quiet", tracking(config), check=False).returncode:
        return None
    both = f"{config['main_branch']}...{tracking(config)}"
    counts = gitrepo.output(root, "rev-list", "--left-right", "--count", both)
    ahead, behind = counts.split()
    return int(ahead), int(behind)


def unpushed_note(root, config):
    """A line for the brief while commits of the main branch wait for a push, or None."""
    if not config["push"]:
        return None
    if url(root) is None:
        return "main is to be pushed but there is no remote: python harness github connect <url>"
    known = distance(root, config)
    if known is None or known[0]:
        count = f"{known[0]} unpushed commits" if known else "never been pushed"
        return f"{config['main_branch']} has {count}; python harness sync pushes them"
    return None


def update_main(root, config):
    """Fetch and move the local main branch forward. Returns (whether the remote answered, notes).

    The caller holds the lock of the main branch.
    """
    if not config["push"]:
        return False, []
    main_root, branch = gitrepo.main_checkout(root), config["main_branch"]
    if url(root) is None:
        return False, [f"warning: harness.json says push, but there is no remote {NAME}; "
                       "run: python harness github connect <url>"]
    failure = fetch(root, config)
    if failure:
        return False, [f"warning: {NAME} did not answer ({failure}); working with the local {branch}"]
    ahead, behind = distance(root, config) or (0, 0)
    if ahead and behind:
        raise HarnessError(
            f"{branch} went apart: {ahead} commits exist only here, {behind} only on {NAME}",
            f'git -C "{main_root}" merge {NAME}/{branch}, then python harness render if {documents.MASTER} conflicts, '
            "python harness check, and python harness sync")
    if behind:
        _move_forward(main_root, branch, tracking(config))
    return True, []


def _move_forward(main_root, branch, target):
    if gitrepo.current_branch(main_root) != branch:
        raise HarnessError(f"{branch} is behind {NAME}, and the main checkout {main_root} is on another branch",
                           f'git -C "{main_root}" switch {branch}')
    discard_generated(main_root)
    result = gitrepo.run(main_root, "merge", "--quiet", "--ff-only", target, check=False)
    if result.returncode:
        raise HarnessError(f"{branch} is behind {NAME} and cannot move forward in {main_root}:\n"
                           + result.stderr.strip(),
                           "commit or move the files git names, then run the command again")


def discard_generated(main_root):
    """Generated files left changed in the main checkout would stop the merge; the merge brings current ones."""
    for path in set(documents.GENERATED) & set(gitrepo.changed_paths(main_root)):
        if gitrepo.names(main_root, "ls-tree", "-z", "--name-only", "HEAD", "--", path):
            gitrepo.run(main_root, "checkout", "--quiet", "HEAD", "--", path)
        else:
            (main_root / path).unlink()


def uses_lfs(root, revision):
    """Whether Git LFS keeps files of this commit. The patterns may stand in the .gitattributes of any folder."""
    return gitrepo.run(root, "--no-literal-pathspecs", "grep", "-q", "-F", "filter=lfs", revision, "--",
                       "*.gitattributes", check=False).returncode == 0


def lfs_is_missing(root):
    return gitrepo.run(root, "lfs", "version", check=False).returncode != 0


def _upload_large_files(root, branch):
    """Git LFS uploads its files in the pre-push hook, which the harness skips. Returns why it failed, or None."""
    if not uses_lfs(root, f"refs/heads/{branch}"):
        return None
    if lfs_is_missing(root):
        return LFS_MISSING
    result = gitrepo.run(root, "lfs", "push", NAME, branch, check=False, timeout=LFS_SECONDS)
    if result.returncode == 0:
        return None
    return (f"Git LFS: {last_line(result.stderr)}. Files that were uploaded stay there, so another try goes on from here; "
            f"without a time limit: git lfs push {NAME} {branch}")


def push_main(root, config):
    """Push the main branch. Returns ("pushed", "rejected" or "failed", notes).

    Rejected means that the remote moved on since the last fetch.
    """
    branch = config["main_branch"]
    found = secretscan.in_commits(root, config, branch, "--not", f"--remotes={NAME}")
    if found:
        places = "\n".join(f"  {finding}" for finding in found)
        return "failed", [f"warning: {branch} was not pushed, it holds what looks like secrets:\n{places}\n"
                          f"  {secretscan.FIX}"]
    failure = _upload_large_files(root, branch)
    if failure:
        return "failed", [f"warning: {branch} was not pushed: {failure}"]
    # The hook would check the files in the main checkout, where somebody may be in the middle of an edit. What the
    # harness pushes was validated before it was committed.
    result = gitrepo.run(root, "push", "--quiet", "--no-verify", NAME, f"refs/heads/{branch}:refs/heads/{branch}",
                         check=False, timeout=PUSH_SECONDS)
    if result.returncode == 0:
        return "pushed", []
    state = "rejected" if "[rejected]" in result.stderr else "failed"
    return state, [f"warning: {branch} was not pushed ({last_line(result.stderr)}); the commits wait here"]


def take_back(main_root, branch, before):
    """Undo the last commits of the main branch, which are not pushed. Other changes in the checkout stay."""
    after = gitrepo.output(main_root, "rev-parse", "HEAD")
    gitrepo.run(main_root, "read-tree", "-m", "-u", after, before)
    gitrepo.run(main_root, "update-ref", f"refs/heads/{branch}", before, after)
