"""The state of the remote, and connecting a project to an empty repository. Works with any git remote."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import cleanup
import config as configuration
import gitrepo
import remote
import secretscan
import workspace
from errors import HarnessError
from project import Change

GH_SECONDS = 15


def status(root):
    main_root = gitrepo.main_checkout(root)
    config = configuration.load(main_root)
    address = remote.url(main_root)
    failure = remote.fetch(main_root, config) if address else None
    known = remote.distance(main_root, config) if address else None
    total = int(gitrepo.output(main_root, "rev-list", "--count", config["main_branch"]))
    return {
        "remote": _without_password(address),
        "reachable": None if address is None else failure is None,
        "failure": failure,
        "push": config["push"],
        "ahead": known[0] if known else total,
        "behind": known[1] if known else 0,
        "hooks": hook_states(root),
        "leftovers": len(cleanup.survey(root)["remove"]),
        "ci": _last_run(main_root, config) if address else None,
    }


def _without_password(address):
    return re.sub(r"(?<=://)[^/@]+@", "", address) if address else None


def _last_run(root, config):
    """The last workflow run of the main branch as text, or None without the gh program or without runs."""
    program = shutil.which("gh")
    if not program:
        return None
    try:
        done = subprocess.run([program, "run", "list", "--branch", config["main_branch"], "--limit", "1", "--json",
                               "status,conclusion,workflowName,url"], cwd=root, capture_output=True,
                              stdin=subprocess.DEVNULL, timeout=GH_SECONDS, encoding="utf-8", errors="replace")
        if done.returncode:
            return f"unknown: {remote.last_line(done.stderr)}"
        runs = json.loads(done.stdout)
        return " ".join(filter(None, (runs[0]["workflowName"], runs[0]["conclusion"] or runs[0]["status"],
                                      runs[0]["url"]))) if runs else None
    except (OSError, ValueError, KeyError, TypeError, subprocess.TimeoutExpired) as error:
        return f"unknown: {type(error).__name__}"


# Hooks of git

HOOKS = {
    "pre-commit": "python harness git-hook pre-commit",
    "pre-push": 'python harness git-hook pre-push "$@"',
}


def _hook_file(root, name):
    folder = Path(gitrepo.output(root, "rev-parse", "--git-path", "hooks"))
    return (folder if folder.is_absolute() else Path(root) / folder) / name


def _mark(name):
    return f"# harness {name}"


def only_lfs(text):
    """Whether a pre-push hook is the one Git LFS writes by itself. Ours does its work, too, so it can take the place."""
    lines = [line.strip() for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    return 'git lfs pre-push "$@"' in lines and all(
        line == 'git lfs pre-push "$@"' or line.startswith("command -v git-lfs ") for line in lines)


def hook_states(root):
    """{hook: "installed", "missing", "outdated" or "foreign"}."""
    states = {}
    for name, line in HOOKS.items():
        path = _hook_file(root, name)
        text = path.read_text(encoding="utf-8", errors="replace") if path.exists() else None
        if text is None:
            states[name] = "missing"
        elif line.split(' "')[0] in text:
            states[name] = "installed"
        else:  # an earlier version of the harness ran another command
            ours = _mark(name) in text or name == "pre-push" and only_lfs(text)
            states[name] = "outdated" if ours else "foreign"
    return states


INSTALL = "python harness install-git-hook"


def missing_hooks(root):
    """Names of the hooks a clone lacks, for git does not copy them. None in a CI run, which commits nothing."""
    if os.environ.get("CI") or not (Path(root) / "harness").is_dir() or gitrepo.shared_folder(root) is None:
        return []
    return [name for name, state in hook_states(root).items() if state in ("missing", "outdated")]


# Hooks are shared by all branches, and some come from before this version of the harness.
ONLY_HERE = "harness/github.py"


def install_hooks(root):
    """Write both hooks, or nothing when one belongs to something else. Returns the paths."""
    shared = gitrepo.require_shared_folder(root)
    by_hand = "add this to your own hook files, before their other commands: " + "; ".join(
        f"{name}: `[ ! -f {ONLY_HERE} ] || {line} || exit 1`" for name, line in HOOKS.items())
    folder = _hook_file(root, "x").parent
    if not folder.resolve().is_relative_to(shared.resolve()):
        raise HarnessError(f"core.hooksPath points to {folder}, which this repository does not own", by_hand)
    states = hook_states(root)
    foreign = [str(_hook_file(root, name)) for name, state in states.items() if state == "foreign"]
    if foreign:
        raise HarnessError(f"{', '.join(foreign)} belongs to something else; nothing was installed", by_hand)
    written = []
    for name, line in HOOKS.items():
        path = _hook_file(root, name)
        if states[name] == "installed" and _mark(name) not in path.read_text(encoding="utf-8", errors="replace"):
            continue  # a hook of the project that calls the harness
        path.parent.mkdir(parents=True, exist_ok=True)
        script = ("#!/bin/sh", _mark(name), f"[ -f {ONLY_HERE} ] || exit 0",
                  f"if command -v python >/dev/null 2>&1; then exec {line}; "
                  f"else exec {line.replace('python', 'python3', 1)}; fi", "")
        path.write_text("\n".join(script), encoding="utf-8", newline="\n")
        path.chmod(0o755)
        written.append(str(path))
    return written


def before_push(root, updates, name=remote.NAME):
    """Reasons to refuse a push. `updates` are the lines git gives the pre-push hook."""
    config = configuration.load(root)
    main_ref = f"refs/heads/{config['main_branch']}"
    reasons, commits = [], []
    for line in updates.splitlines():
        _, commit, target, there = line.split()
        deletes = not commit.strip("0")
        if not deletes:
            commits.append(commit)
        if target != main_ref:
            continue
        if deletes:
            reasons.append(f"{config['main_branch']} is never deleted on the remote")
        elif there.strip("0") and not gitrepo.is_ancestor(root, there, commit):
            reasons.append(f"the remote {config['main_branch']} has commits that this push would drop; run: "
                           "python harness sync")
    if commits:
        found = secretscan.in_commits(root, config, *commits, "--not", f"--remotes={name}")
        reasons += [f"looks like a secret: {finding}" for finding in found]
        if found:
            reasons.append(secretscan.FIX + ". A committed value stays in the history until the commits are rewritten")
    return reasons, bool(commits)


def upload_large_files(root, updates, arguments):
    """What the pre-push hook of Git LFS does, for the harness has its place. Returns the exit code."""
    commits = [line.split()[1] for line in updates.splitlines()]
    if not any(commit.strip("0") and remote.uses_lfs(root, commit) for commit in commits):
        return 0
    if remote.lfs_is_missing(root):
        print(f"harness: {remote.LFS_MISSING}", file=sys.stderr)
        return 1
    # Not captured: the person who pushes sees the progress.
    return subprocess.run(["git", "lfs", "pre-push", *arguments], cwd=root, input=updates.encode()).returncode


# Connecting

def connect(root, address):
    """Push the project to `address` and keep pushing from then on. Creates and changes nothing on the host."""
    main_root = gitrepo.main_checkout(root)
    config = configuration.load(main_root)
    branch = config["main_branch"]
    if re.search(r"://[^/@]*:[^/@]*@", address) or re.search(r"://[^/@]{20,}@", address):
        raise HarnessError("the address holds a password or token, which git would store as plain text",
                           "give the address without it and sign in through the credential helper of git or SSH")
    present = remote.url(main_root)
    if present and present != address:
        raise HarnessError(f"{remote.NAME} is already {_without_password(present)}",
                           f"git remote remove {remote.NAME}, if that remote is no longer wanted")
    workspace.require_main_ready(main_root, [configuration.FILE_NAME])
    _check_address(main_root, address, branch)
    found = secretscan.in_commits(main_root, config, branch)
    if found:
        raise HarnessError("nothing was pushed, the history holds what looks like secrets:\n"
                           + "\n".join(f"  {finding}" for finding in found), secretscan.FIX
                           + ". A value in an old commit stays readable until the history is rewritten")
    if not present:
        gitrepo.run(main_root, "remote", "add", remote.NAME, address)
    try:
        with workspace.main_lock(root):
            remote.update_main(main_root, {**config, "push": True})
            state, notes = remote.push_main(main_root, config)
        if state != "pushed":
            raise HarnessError("\n".join(notes).removeprefix("warning: "), f"python harness github connect {address}")
    except HarnessError:
        if not present:
            gitrepo.run(main_root, "remote", "remove", remote.NAME, check=False)
        raise
    gitrepo.run(main_root, "branch", f"--set-upstream-to={remote.NAME}/{branch}", branch, check=False)
    return _remember_push(root, main_root) if not config["push"] else []


def _check_address(root, address, branch):
    listed = gitrepo.run(root, "ls-remote", address, check=False, timeout=remote.FETCH_SECONDS)
    if listed.returncode:
        raise HarnessError(f"{address} cannot be reached: {remote.last_line(listed.stderr)}",
                           "create an empty repository there; `git ls-remote <url>` must work without a question")
    refs = dict(reversed(line.split("\t")) for line in listed.stdout.splitlines() if "\t" in line)
    if not refs:
        return
    target = f"refs/heads/{branch}"
    if target in refs:
        gitrepo.run(root, "fetch", "--quiet", address, target, timeout=remote.PUSH_SECONDS)
        if gitrepo.run(root, "merge-base", branch, "FETCH_HEAD", check=False).returncode == 0:
            return
    raise HarnessError(f"{address} already has a history that is not the one of this project",
                       "use an empty repository, created without a README, license or .gitignore")


def _remember_push(root, main_root):
    def build(project):
        given = json.loads((Path(main_root) / configuration.FILE_NAME).read_text(encoding="utf-8-sig"))
        given["push"] = True
        text = json.dumps(given, indent=2, ensure_ascii=False) + "\n"
        return Change(writes={configuration.FILE_NAME: text}), "Push main to the remote", None

    _, notes = workspace.commit_state(root, build)
    return notes + workspace.sync(main_root)[1]
