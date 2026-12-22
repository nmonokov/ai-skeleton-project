"""Git calls of the harness."""

import os
import signal
import subprocess
import tempfile
from functools import lru_cache
from pathlib import Path

from errors import HarnessError

# A git hook runs with these set; they would redirect calls meant for another checkout.
INHERITED = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_PREFIX", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY")


def run(folder, *arguments, check=True, text=None, index=None, timeout=None):
    """`text` goes to standard input; `index` is a file to use instead of the index of the checkout.

    `timeout` marks a call that uses the network. It never asks for a password and counts as failed when time is up.
    """
    environment = {key: value for key, value in os.environ.items() if key not in INHERITED}
    environment["GIT_TERMINAL_PROMPT"] = "0"
    environment["LC_ALL"] = "C"
    if index:
        environment["GIT_INDEX_FILE"] = str(index)
    if timeout:
        environment.update(_without_questions(folder, environment))
    command = ["git", "--literal-pathspecs", "-c", "core.quotepath=off", *arguments]
    try:
        # Bytes, because text mode would write Windows line endings into a blob.
        result = run_limited(command, folder, environment, timeout) if timeout else subprocess.run(
            command, cwd=folder, env=environment, input=(text or "").encode(), capture_output=True)
    except OSError as error:
        raise HarnessError(f"git could not run: {error}", "install git and make sure it is in PATH") from None
    result.stdout = result.stdout.decode("utf-8", "replace").replace("\r\n", "\n")
    result.stderr = result.stderr.decode("utf-8", "replace").replace("\r\n", "\n")
    if check and result.returncode:
        reason = (result.stderr or result.stdout).strip()
        raise HarnessError(f"git {' '.join(arguments[:3])} failed in {folder}:\n{reason}")
    return result


def _without_questions(folder, environment):
    """Settings that make git and its helpers fail instead of asking somebody who is not there."""
    ssh = environment.get("GIT_SSH_COMMAND") or _configured_ssh(folder)
    settings = {"GIT_ASKPASS": "", "SSH_ASKPASS": "", "GCM_INTERACTIVE": "never"}
    if ssh or not environment.get("GIT_SSH"):
        settings["GIT_SSH_COMMAND"] = f"{ssh or 'ssh'} -o BatchMode=yes -o ConnectTimeout=10"
    return settings


@lru_cache(maxsize=None)
def _configured_ssh(folder):
    return run(folder, "config", "core.sshCommand", check=False).stdout.strip()


def run_limited(command, folder, environment, timeout):
    """Run a program that may hang or leave a helper behind. A failure code and a line of text when time is up."""
    # Output goes to files: with pipes, a helper that outlives git would keep this process waiting for their end.
    with tempfile.TemporaryFile() as out, tempfile.TemporaryFile() as error:
        process = subprocess.Popen(command, cwd=folder, env=environment, stdin=subprocess.DEVNULL, stdout=out,
                                   stderr=error, start_new_session=True)
        try:
            process.wait(timeout)
        except subprocess.TimeoutExpired:
            _stop_tree(process)
            error.write(f"no answer within {timeout} s".encode())
        out.seek(0)
        error.seek(0)
        return subprocess.CompletedProcess(command, process.returncode, out.read(), error.read())


def _stop_tree(process):
    """Stop git and the helpers it started, such as ssh."""
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(process.pid)], capture_output=True)
    else:
        try:
            os.killpg(process.pid, signal.SIGKILL)
        except (ProcessLookupError, PermissionError):  # it ended meanwhile; macOS answers with the second
            pass
    process.wait()


def output(folder, *arguments):
    return run(folder, *arguments).stdout.strip()


def commit_unchecked_out(root, writes, deletes, message):
    """Commit changes on top of HEAD without touching the files, the index or the branch. Returns (commit, tree)."""
    with tempfile.TemporaryDirectory() as folder:
        index = Path(folder) / "index"
        run(root, "read-tree", "HEAD", index=index)
        for path, text in writes.items():
            blob = run(root, "hash-object", "-w", "--stdin", text=text).stdout.strip()
            run(root, "update-index", "--add", "--cacheinfo", f"100644,{blob},{path}", index=index)
        for path in deletes:
            run(root, "update-index", "--force-remove", "--", path, index=index)
        tree = run(root, "write-tree", index=index).stdout.strip()
    return output(root, "commit-tree", tree, "-p", "HEAD", "-m", message), tree


def names(folder, *arguments):
    """Output of a git command that was asked for NUL-separated names."""
    return [name for name in run(folder, *arguments).stdout.split("\0") if name]


def git_folder(root):
    """The git folder of this worktree, or None. Read without git, because hooks call this on every tool use."""
    entry = Path(root) / ".git"
    if entry.is_dir():
        return entry
    try:
        text = entry.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return Path(os.path.normpath(Path(root) / text.removeprefix("gitdir:").strip()))


def shared_folder(root):
    """The git folder all worktrees share, or None outside a repository."""
    folder = git_folder(root)
    if folder is None:
        return None
    try:
        common = (folder / "commondir").read_text(encoding="utf-8").strip()
    except OSError:
        return folder
    return Path(os.path.normpath(folder / common))


def require_shared_folder(root):
    folder = shared_folder(root)
    if folder is None:
        raise HarnessError(f"{root} is not the top folder of a git checkout", "git init -b main")
    return folder


def current_branch(root):
    """The checked-out branch, or None when HEAD is detached."""
    try:
        head = (git_folder(root) / "HEAD").read_text(encoding="utf-8").strip()
    except (OSError, TypeError):
        return None
    prefix = "ref: refs/heads/"
    return head[len(prefix):] if head.startswith(prefix) else None


def worktrees(root):
    """[{"path", "branch"}], the main checkout first."""
    result = []
    for line in run(root, "worktree", "list", "--porcelain").stdout.splitlines():
        if line.startswith("worktree "):
            result.append({"path": Path(line[len("worktree "):]), "branch": None})
        elif line.startswith("branch refs/heads/"):
            result[-1]["branch"] = line[len("branch refs/heads/"):]
    return result


def main_checkout(root):
    shared = require_shared_folder(root)
    return shared.parent if shared.name == ".git" else worktrees(root)[0]["path"]


def is_main_checkout(root):
    return git_folder(root) == shared_folder(root)


def files(root):
    """Tracked files and new ones that are not ignored, without nested worktrees."""
    listed = names(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard")
    return {name for name in listed if not name.endswith("/")}


def changed_paths(root, untracked=True):
    """Paths with uncommitted changes."""
    mode = "all" if untracked else "no"
    entries = names(root, "status", "--porcelain", "-z", "--no-renames", f"--untracked-files={mode}")
    return [entry[3:] for entry in entries]


def branch_exists(root, branch):
    return run(root, "rev-parse", "--verify", "--quiet", f"refs/heads/{branch}", check=False).returncode == 0


def is_ancestor(root, first, second):
    return run(root, "merge-base", "--is-ancestor", first, second, check=False).returncode == 0


def merging(root):
    return (git_folder(root) / "MERGE_HEAD").exists()
