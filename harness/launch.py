"""Starts an opened session from the terminal, with the program `claude`. The desktop app has start_session for that."""

import os
import re
import shutil

import gitrepo
import registry
from errors import HarnessError

START_SECONDS = 60
# These name the session that runs this command. The new one would take them for its own.
OWN = ("CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_HOST_SESSION_ID", "CLAUDE_PROJECT_DIR")


def start(root, key, opened, again, foreground=False):
    """Make the worktree a task needs and start `claude --bg` there; with `foreground`, only say how to start it.

    `opened` is what `sessions.open_session` returned, `again` the command that opens the same session. When claude does
    not start, the worktree and the number are taken back. Returns {"title", "key", "folder", "branch", "command",
    "output"}; the output of claude is None when it was not run.
    """
    main_root = gitrepo.main_checkout(root)
    branch = key if opened["use_worktree"] else None
    folder = main_root / ".claude" / "worktrees" / key if branch else main_root
    if branch:
        try:
            gitrepo.run(main_root, "worktree", "add", "--quiet", "-b", branch, str(folder), opened["source_branch"])
        except HarnessError:
            registry.remove(root, key)
            raise
    # The whole prompt has many lines and quotes, which not every shell and start script passes on unchanged.
    title, prompt = _without_quotes(opened["title"]), first_prompt(key)
    result = {"title": opened["title"], "key": key, "folder": str(folder), "branch": branch, "output": None,
              "command": owner_line(folder, opened["title"], key)}
    if foreground:
        return result
    failure, result["output"] = _run(folder, title, prompt)
    if failure:
        state = "The number and the worktree were taken back" if _take_back(main_root, key, folder, branch, opened) \
            else f"Something has worked in {folder} already, so it stays; look with: claude agents"
        raise HarnessError(f"claude did not start the session: {failure}\n{state}",
                           f"{again} --foreground, then run the line it prints in a terminal")
    return result


def first_prompt(key):
    return f"Run this command and do what it prints: python harness session prompt {key}"


def owner_line(folder, title, key):
    """What the owner runs in a terminal to have the session in front of them."""
    return f"cd {_quoted(str(folder))}; claude --name {_quoted(_without_quotes(title))} {_quoted(first_prompt(key))}"


def _run(folder, title, prompt):
    """(why it failed or None, output). Never passes a permission option: that is the owner's own setting."""
    program = shutil.which("claude")
    if not program:
        return "there is no program `claude` in PATH", None
    environment = {name: value for name, value in os.environ.items() if name not in OWN}
    try:
        done = gitrepo.run_limited([program, "--bg", "--name", title, prompt], folder, environment, START_SECONDS)
    except OSError as error:
        return str(error), None
    output, error = (text.decode("utf-8", "replace").strip() for text in (done.stdout, done.stderr))
    return (error or output or f"exit code {done.returncode}") if done.returncode else None, output


def _take_back(main_root, key, folder, branch, opened):
    """Undo the start unless the session has reported or left something. Returns whether it was undone."""
    entry = registry.get(main_root, key)
    if entry is None or entry["state"] != "opened":
        return False
    if branch:
        commit = gitrepo.output(main_root, "rev-parse", f"refs/heads/{opened['source_branch']}")
        if gitrepo.changed_paths(folder) or gitrepo.output(folder, "rev-parse", "HEAD") != commit:
            return False
        if gitrepo.run(main_root, "worktree", "remove", str(folder), check=False).returncode:
            return False
        gitrepo.run(main_root, "branch", "-D", branch, check=False)
    registry.remove(main_root, key)
    return True


def _without_quotes(text):
    """PowerShell takes the curly ones for quotes, too."""
    return re.sub("[\"'\u2018-\u201f]", "", text)


def _quoted(text):
    """One word in PowerShell and in a POSIX shell alike."""
    return f"'{text}'" if "'" not in text else f'"{text}"'
