"""Shell commands a session should not run, each with the command to use instead.

It guards against habits and is no security boundary: whatever it cannot read for certain, it lets through.
"""

import fnmatch
import os
import re
from pathlib import Path

import config as configuration
import documents
import gitrepo
import patterns

PREFIXES = {"then", "do", "else", "if", "while", "until", "!", "time", "command", "sudo", "builtin"}
FILE_COMMANDS = {"mv", "move", "move-item", "mi", "ren", "rename-item", "rni", "rm", "del", "erase", "rd", "rmdir",
                 "ri", "remove-item"}
EVERYTHING = {".", "./", ":/", "*", ":/."}
# Options whose value is the next word, for the subcommands that are read here.
VALUE_OPTIONS = {
    "commit": {"--message", "--file", "--author", "--date", "--template", "--reuse-message", "--reedit-message",
               "--fixup", "--squash", "--trailer", "--cleanup", "--pathspec-from-file"},
    "push": {"--push-option", "--repo", "--receive-pack", "--exec"},
    "clean": {"--exclude"}, "restore": {"--source", "--pathspec-from-file"}, "checkout": {"--pathspec-from-file"},
}
VALUE_LETTERS = {"commit": "mFCct", "push": "o", "clean": "e", "restore": "s", "checkout": "bB"}
ATTACHED_LETTERS = {"commit": "Su"}  # what follows in the same word is their value
HEREDOC = re.compile(r"<<-?\s*(['\"]?)([\w.-]+)\1")


class Unsure(Exception):
    pass


def refusal(command, shell, folder, free=False, commits=None):
    """Why the command is not allowed, or None. `folder` is where it runs, `shell` is "bash" or "powershell".

    `free` is a session of a category other than Tasks: it commits code in the main checkout, too. What a running task
    covers is refused to every session. `commits` is a list that takes the paths of all commits, refused or not.
    """
    try:
        commands = split_commands(command, shell)
    except Unsure:
        return None
    folder = Path(folder)
    added = []  # named by a git add earlier in the same line, so not staged yet
    for words in commands:
        if shell == "powershell":  # it takes both separators, also on Linux and macOS
            words = [word.replace("\\", "/") for word in words]
        while words and (words[0] in PREFIXES or re.fullmatch(r"\w+=.*", words[0], re.S)):
            words = words[1:]
        if not words:
            continue
        program = re.split(r"[/\\]", words[0])[-1].lower().removesuffix(".exe")
        reason = None
        if program in ("cd", "set-location", "sl", "pushd"):
            places = [word for word in words[1:] if not word.startswith("-")]
            folder = _resolve(folder, places[0]) if len(places) == 1 else None
        elif program == "git":
            reason = _git(words[1:], folder, added, free, [] if commits is None else commits)
        elif program in FILE_COMMANDS:
            reason = _files(words[1:], folder, program)
        if reason:
            return reason
    return None


# Reading a command line

def split_commands(text, shell):
    """The simple commands of a line, each a list of words without quotes. Raises Unsure."""
    powershell = shell == "powershell"
    escape = "`" if powershell else "\\"
    commands, words = [], []
    word = None  # None between words, so that '' still counts as one
    drop = False  # the next word is the target of a redirection
    heredocs = []
    position = 0

    def end_word():
        nonlocal word, drop
        if word is not None:
            if not drop:
                words.append(word)
            word, drop = None, False

    def end_command():
        nonlocal words
        end_word()
        if words:
            commands.append(words)
        words = []

    while position < len(text):
        character = text[position]
        if powershell and word is None and text.startswith(("@'", '@"'), position):
            closing = text.find("\n" + text[position + 1] + "@", position + 2)
            if closing < 0:
                raise Unsure
            word = text[position + 2:closing]
            position = closing + 3
        elif character == escape and position + 1 < len(text):
            if text[position + 1] != "\n":
                word = (word or "") + text[position + 1]
            position += 2
        elif character == "'":
            closing = text.find("'", position + 1)
            if closing < 0:
                raise Unsure
            word = (word or "") + text[position + 1:closing]
            position = closing + 1
        elif character == '"':
            closing = _closing_quote(text, position + 1, escape)
            word = (word or "") + text[position + 1:closing]
            position = closing + 1
        elif text.startswith("$(", position):
            closing = _closing_parenthesis(text, position + 2, escape)
            word = (word or "") + text[position:closing + 1]
            position = closing + 1
        elif character == "\n":
            end_command()
            position += 1
            while heredocs:
                position = _after_heredoc(text, position, heredocs.pop(0))
        elif character == "#" and word is None:
            position = text.find("\n", position)
            if position < 0:
                break
        elif character.isspace():
            end_word()
            position += 1
        elif not powershell and text.startswith("<<", position) and not text.startswith("<<<", position):
            match = HEREDOC.match(text, position)
            if not match:
                raise Unsure
            end_word()
            heredocs.append(match.group(2))
            position = match.end()
        elif character in "<>" or text.startswith("&>", position):
            if word is not None and word.isdigit():
                word = None  # the 2 of 2>
            end_word()
            position = re.compile(r"[<>&|]+").match(text, position).end()
            if text.startswith("(", position):
                raise Unsure
            drop = True
        elif character in ";|&()" or character in "{}" and word is None and _stands_alone(text, position):
            end_command()
            position += 1
        else:
            word = (word or "") + character
            position += 1
    end_command()
    return commands


def _stands_alone(text, position):
    return text[position + 1:position + 2] in ("", " ", "\t", "\n", ";", "}")


def _after_heredoc(text, position, delimiter):
    match = re.compile(rf"^\t*{re.escape(delimiter)}[ \t]*(?:\n|\Z)", re.M).search(text, position)
    if not match:
        raise Unsure
    return match.end()


def _closing_quote(text, position, escape):
    while position < len(text):
        if text[position] == escape:
            position += 2
        elif text[position] == '"':
            return position
        elif text.startswith("$(", position):
            position = _closing_parenthesis(text, position + 2, escape) + 1
        else:
            position += 1
    raise Unsure


def _closing_parenthesis(text, position, escape):
    heredocs = []
    depth = 1
    while position < len(text):
        character = text[position]
        heredoc = HEREDOC.match(text, position) if character == "<" and escape == "\\" else None
        if heredoc:
            heredocs.append(heredoc.group(2))
            position = heredoc.end()
            continue
        if character == escape:
            position += 1
        elif character == "'":
            position = text.find("'", position + 1)
            if position < 0:
                raise Unsure
        elif character == '"':
            position = _closing_quote(text, position + 1, escape)
        elif character == "\n":
            while heredocs:
                position = _after_heredoc(text, position + 1, heredocs.pop(0)) - 1
        elif character in "()":
            depth += 1 if character == "(" else -1
            if depth == 0:
                return position
        position += 1
    raise Unsure


def _resolve(folder, name):
    """The absolute path a word stands for, or None when only the shell knows."""
    if folder is None or not name or re.search(r"[$`~]", name):
        return None
    if os.name == "nt":
        name = re.sub(r"^/([a-zA-Z])(?=/|$)", r"\1:/", name)  # Git Bash
    return Path(os.path.abspath(folder / name))


# Git

def _git(words, folder, added, free, commits):
    while words and words[0].startswith("-"):
        if words[0] == "-C" and len(words) > 1:
            folder = _resolve(folder, words[1])
            words = words[2:]
        elif words[0] == "-c":
            words = words[2:]
        elif words[0].startswith(("--git-dir", "--work-tree", "--namespace")):
            return None
        else:
            words = words[1:]
    root = configuration.find_root(folder) if folder else None
    if not words or root is None or gitrepo.shared_folder(root) is None:
        return None
    name, words = words[0], words[1:]
    if name == "add":
        return _add(words, folder, root, added)
    if name == "commit":
        return _commit(words, folder, root, added, free, commits)
    if name == "push":
        return _push(words, root)
    if name == "branch":
        return _branch(words, root)
    if name in ("reset", "clean", "checkout", "restore"):
        return _discard(name, words, root)
    if name in ("mv", "rm"):
        return _files(words, folder, f"git {name}")
    return None


def _options(name, words):
    """(options, other words). Short options come one letter each; values of options are left out."""
    options, others = set(), []
    position = 0
    while position < len(words):
        word = words[position]
        position += 1
        if word == "--":
            others += words[position:]
            break
        if word.startswith("--"):
            options.add(word.split("=")[0])
            position += word in VALUE_OPTIONS.get(name, ())
        elif word.startswith("-") and len(word) > 1:
            for index, letter in enumerate(word[1:], 2):
                options.add(f"-{letter}")
                if letter in VALUE_LETTERS.get(name, ""):
                    position += index == len(word)
                    break
                if letter in ATTACHED_LETTERS.get(name, ""):
                    break
        else:
            others.append(word)
    return options, others


NAME_THE_PATHS = ("Several agents may work in one checkout, and this takes the files of all of them. Name the paths: "
                  'git add <path> <path>, then git commit -m "<what changed>" -- <path> <path>')


def _in_project(paths, folder, root):
    """The paths as seen from the top of the project. One that only the shell can read stays as it is."""
    resolved = [(path, _resolve(folder, path)) for path in paths]
    return [place.relative_to(root).as_posix() if place and place.is_relative_to(root) else path
            for path, place in resolved]


def _add(words, folder, root, added):
    options, paths = _options("add", words)
    if options & {"-n", "--dry-run"}:
        return None
    if EVERYTHING & set(paths) or not paths and options & {"-A", "--all", "-u", "--update"}:
        return NAME_THE_PATHS
    added += _in_project(paths, folder, root)
    return None


def _commit(words, folder, root, added, free, commits):
    options, paths = _options("commit", words)
    if "--dry-run" in options:
        return None
    if options & {"-n", "--no-verify"}:
        return ("--no-verify skips the checks of the project. Run python harness check, correct what it names and "
                "commit without the option")
    if options & {"-a", "--all"} or EVERYTHING & set(paths):
        return NAME_THE_PATHS
    return _on_main(root, _in_project(paths, folder, root), added, free, commits)


def _on_main(root, paths, added, free, commits):
    """What may be committed straight to the main branch while tasks run beside it."""
    main_branch = configuration.load(root)["main_branch"]
    if gitrepo.merging(root):  # it brings the work of others along
        return None
    named = _files_below(root, paths or [*gitrepo.names(root, "diff", "--cached", "--name-only", "-z"), *added])
    commits += named
    if not gitrepo.is_main_checkout(root) or gitrepo.current_branch(root) != main_branch:
        return None
    taken = _taken(root, main_branch, named)
    if free or taken:
        return taken
    running = sorted(path.name[:6] for path in (root / documents.place("tasks", "in-progress")).glob("T-*.md"))
    code = [path for path in named if not _is_document(path)]
    if not code or not running:
        return None
    return (f"{', '.join(code[:5])} would go straight to {main_branch} while {', '.join(running)} is in progress. Code "
            "goes through a task in its own worktree: python harness task new, then python harness session open")


def _taken(root, main_branch, named):
    import tasks
    for task, covered in tasks.taken(root, main_branch):
        hit = [path for path in named if patterns.matches_any(path, covered)]
        if hit:
            return (f"{', '.join(hit[:5])} belongs to {task.get('id')} ({task.get('title')}), which is in progress. Leave it "
                    "to that task, or agree with the owner. Everything else can be committed: name the other paths")
    return None


def _files_below(root, paths):
    """The paths, with each folder replaced by the changed files in it."""
    folders = [path for path in paths if (root / path).is_dir()]
    changed = gitrepo.changed_paths(root) if folders else []
    below = [name for name in changed if any(name.startswith(f"{folder}/") for folder in folders)]
    return list(dict.fromkeys([path for path in paths if path not in folders] + below))


def _is_document(path):
    path = path.replace("\\", "/").removeprefix("./")
    return path.endswith(".md") or path == configuration.FILE_NAME \
        or path.split("/")[0] in (documents.FOLDER, ".claude", "harness")


def _discard(name, words, root):
    """Commands that throw away uncommitted work. The main checkout holds that of several sessions."""
    options, names = _options(name, words)
    everything = bool(EVERYTHING & set(names))
    if name == "reset":
        hit = "--hard" in options
    elif name == "clean":
        hit = options & {"-f", "--force"} and not options & {"-n", "--dry-run"} and (everything or not names)
    elif name == "checkout":
        hit = everything or options & {"-f", "--force"} and "--" not in words
    else:
        hit = everything and (not options & {"-S", "--staged"} or options & {"-W", "--worktree"})
    if not hit or not gitrepo.is_main_checkout(root):
        return None
    return (f"git {name} would throw away the uncommitted work of every session in the main checkout. Name your own files: "
            "git restore <path>, or git clean -f <path> for new ones. To undo a commit: git revert <commit>")


def _push(words, root):
    options, others = _options("push", words)
    if options & {"-n", "--dry-run"}:
        return None
    if "--no-verify" in options:
        return "--no-verify skips the search for secrets and the checks. Push without the option"
    main_branch = configuration.load(root)["main_branch"]
    current = gitrepo.current_branch(root)
    refspecs = others[1:] or [current or "HEAD"]
    delete_all = bool(options & {"-d", "--delete"})
    deleted = {_target_branch(refspec, current) for refspec in others[1:] if delete_all or refspec.startswith(":")}
    if main_branch in deleted:
        return f"{main_branch} is never deleted. To remove finished branches: python harness cleanup"
    targets = {_target_branch(refspec, current) for refspec in refspecs}
    reaches_main = main_branch in targets or options & {"--all", "--mirror", "--branches"}
    forces = options & {"-f", "--force"} or any(refspec.startswith("+") for refspec in refspecs)
    if reaches_main and (forces or "--force-with-lease" in options):
        return (f"{main_branch} is never pushed by force, others build on it. Bring the remote state in: "
                "python harness sync")
    if forces and not deleted:
        pushed = " ".join(sorted(target or "<branch>" for target in targets))
        return ("--force can overwrite commits you have not seen, and rewriting pushed history needs the owner's yes. After "
                f"it, for a branch of your own: git push --force-with-lease {others[0] if others else 'origin'} {pushed}")
    return None


def _target_branch(refspec, current):
    target = refspec.lstrip("+").split(":")[-1].removeprefix("refs/heads/")
    return current if target in ("HEAD", "@") else target


def _branch(words, root):
    options, names = _options("branch", words)
    main_branch = configuration.load(root)["main_branch"]
    if options & {"-d", "-D", "--delete"} and main_branch in names:
        return f"{main_branch} is never deleted. To remove finished branches: python harness cleanup"
    return None


# Files of tasks and issues

def _files(words, folder, program):
    end = words.index("--") if "--" in words else len(words)
    for word in [word for word in words[:end] if not word.startswith("-")] + words[end + 1:]:
        path = _resolve(folder, word)
        root = configuration.find_root(path.parent) if path else None
        if root is None or not path.is_relative_to(root):
            continue
        hit = _document_hit(root, path.relative_to(root).as_posix())
        if hit:
            kind, commands = ("task", "task claim, block, release, cancel or complete") \
                if documents.kind_of(hit) == "task" else ("issue", "issue close, or task complete for a fixed one")
            return (f"`{program}` on {hit}: the folder of a {kind} is its status and changes only through the harness. "
                    f"Use python harness {commands}")
    return None


def _document_hit(root, path):
    """A task or issue file the path stands for, contains or matches. A second copy of an ID may be deleted."""
    if path.split("/")[0] != documents.FOLDER:
        return None
    files = [file.relative_to(root).as_posix() for file in (root / documents.FOLDER).glob("*/*/*.md")]
    known = [name for name in files if documents.kind_of(name) in ("task", "issue")]
    if path in known:
        identifier = documents.ANY_ID.match(path.rsplit("/", 1)[1])
        copies = [name for name in known if identifier and f"/{identifier.group()}" in name]
        return path if len(copies) < 2 else None
    inside = [name for name in known if name.startswith(path + "/") or fnmatch.fnmatchcase(name, path)]
    return inside[0] if inside else path if documents.kind_of(path) in ("task", "issue") else None
