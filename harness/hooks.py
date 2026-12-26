"""Claude Code hooks. They read the event as JSON from standard input and must never break a session."""

import json
import os
import re
import sys
from pathlib import Path

import config as configuration
import documents
import gitrepo
import headers
import patterns
import registry

EDIT_TOOLS = ("Edit", "Write", "NotebookEdit")
SHELL_TOOLS = {"Bash": "bash", "PowerShell": "powershell"}
SESSION_KEY = re.compile(r"python3? harness (?:brief --session|session prompt) ([^\s`]+)")
# What the main session writes to a session it starts for a category; the skill category-session has the words. The desktop
# app puts a reminder and the background before them, so they begin a line, not always the prompt.
CATEGORY_SESSION = re.compile(r"^[ \t]*You are the category session [\"'<]?([^.\n\"'>]+)", re.MULTILINE)
CREATE_COMMANDS = {
    "tasks": "python harness task new --help",
    "issues": "python harness issue new --help",
    "knowledge": 'python harness where "<fact>", then python harness kb new --help',
    "discovery": "python harness discovery new --help",
}


def main(event):
    """Always returns 0. A failure of the harness is one line on standard error."""
    try:
        payload = json.loads(sys.stdin.buffer.read().decode("utf-8-sig"))
        answer = run(event, payload)
        if answer:
            print(json.dumps(answer, ensure_ascii=False))
    except Exception as error:
        text = " ".join(str(error).split())
        print(f"harness hook {event}: {type(error).__name__}: {text}", file=sys.stderr)
    return 0


def run(event, payload):
    """The answer to an event as a dictionary, or None."""
    # Desktop worktree sessions take their hook settings from the main checkout, so CLAUDE_PROJECT_DIR names that one.
    root = configuration.find_root(payload.get("cwd") or ".")
    root = root or configuration.find_root(os.environ.get("CLAUDE_PROJECT_DIR") or ".")
    handler = HANDLERS.get(event.replace("-", "").lower())
    if root is None or handler is None:
        return None
    return handler(root, payload)


def _context(event, parts):
    text = "\n\n".join(part for part in parts if part)
    return {"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}} if text else None


def _session_start(root, payload):
    import briefing
    import projects
    projects.register(root)
    entry = registry.identify(root, payload.get("session_id"))
    return _context("SessionStart", [briefing.brief(root, entry=entry)])


def _user_prompt(root, payload):
    prompt = payload.get("prompt") or ""
    key = SESSION_KEY.search(prompt)
    entry = registry.identify(root, payload.get("session_id"), title=payload.get("session_title"),
                              key=key.group(1) if key else None, create=True)
    category = CATEGORY_SESSION.search(prompt)
    if category and registry.leads(entry):
        name = category.group(1).strip()
        entry = registry.update(root, entry["key"], leads=name, title=name)
    return _context("UserPromptSubmit", [*_inbox(root, entry), _usage(root, entry, payload)])


def _stop(root, payload):
    """Only notes the state: any output here could keep the session from ending."""
    entry = registry.identify(root, payload.get("session_id"))
    if entry:
        _usage(root, entry, payload, announce=False)


# Before a tool

def _before_tool(root, payload):
    tool = payload.get("tool_name")
    if tool in SHELL_TOOLS:
        reason = _command_refusal(root, payload, SHELL_TOOLS[tool])
    elif tool in EDIT_TOOLS:
        root, path = _target(root, payload)
        reason = path and _refusal(root, path)
    else:
        return None
    if not reason:
        return None
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny",
                                   "permissionDecisionReason": reason}}


def _command_refusal(root, payload, shell):
    import commandguard
    command = (payload.get("tool_input") or {}).get("command") or ""
    entry = registry.of_claude_session(root, payload.get("session_id")) if "commit" in command else None
    free = bool(entry) and configuration.works_freely(configuration.load(root), entry)
    commits = []
    reason = commandguard.refusal(command, shell, payload.get("cwd") or root, free, commits)
    if commits:  # programs make many of these files, so no edit has recorded them
        entry = entry or registry.identify(root, payload.get("session_id"), title=payload.get("session_title"), create=True)
        _overlap(root, entry, commits, in_subagent=True)
    return reason


def _target(root, payload):
    """(checkout the edited file is in, path inside it or None)."""
    given = payload.get("tool_input") or {}
    name = given.get("file_path") or given.get("notebook_path")
    if not name:
        return root, None
    absolute = Path(os.path.abspath(os.path.join(payload.get("cwd") or root, name)))
    root = configuration.find_root(absolute.parent) or root
    try:
        return root, absolute.relative_to(root).as_posix()
    except ValueError:
        return root, None


def _refusal(root, path):
    name = _same_case(path)
    if name.startswith("harness/"):
        return ("harness/ is the same in every project and is not edited here. Report what is missing to the owner; "
                "changes come with: python harness upgrade --from <skeleton folder>")
    if name in map(_same_case, documents.GENERATED):
        return f"{path} is generated. Change the header of the document it lists, then run: python harness render"
    folder, _, rest = name.partition("/")
    top = rest.split("/")[0] if folder == documents.FOLDER else None
    if top in CREATE_COMMANDS and not (Path(root) / path).exists():
        return f"Files in {documents.place(top)}/ are created by the harness, then edited. Use: {CREATE_COMMANDS[top]}"
    if top == "tasks":
        return _foreign_task(root, path)
    return None


def _same_case(path):
    """Windows and macOS open master.md when asked for MASTER.md."""
    return path.lower() if sys.platform in ("win32", "darwin") else path


def _foreign_task(root, path):
    """The main branch says who holds a task; this worktree may have an older state."""
    identifier = documents.TASK_ID.match(path.rsplit("/", 1)[1])
    if not identifier or gitrepo.shared_folder(root) is None:
        return None
    task_id, branch = identifier.group(), gitrepo.current_branch(root)
    for folder in ("in-progress", "blocked"):
        for file in (gitrepo.main_checkout(root) / documents.place("tasks", folder)).glob(f"{task_id}*.md"):
            try:
                text = file.read_text(encoding="utf-8-sig")
                holder = documents.parse(documents.place("tasks", folder, file.name), text)
            except headers.HeaderError:
                continue
            if holder.get("branch") and holder.get("branch") != branch:
                return (f"{task_id} is held by branch {holder.get('branch')}, this is {branch}. Only that session "
                        f"edits it. To take it over: python harness task claim {task_id} --resume")
    return None


# After a tool

def _after_tool(root, payload):
    in_subagent = bool(payload.get("agent_id"))
    entry = registry.identify(root, payload.get("session_id"), title=payload.get("session_title"), create=True,
                              moved=not in_subagent)
    parts = []
    if payload.get("tool_name") in EDIT_TOOLS:
        file_root, path = _target(root, payload)
        if path and path not in documents.GENERATED:
            parts += [_overlap(root, entry, [path], in_subagent), _broken(file_root, path)]
    if not in_subagent:  # a subagent has its own window, and a message it takes would not reach the session
        parts += [*_inbox(root, entry), _usage(root, entry, payload)]
    return _context("PostToolUse", parts)


def _broken(root, path):
    if not path.endswith(".md"):
        return None
    import validate
    from project import Project
    found = [problem for problem in validate.problems(Project.load(root)) if problem.path == path]
    if not found:
        return None
    return "The harness found problems in the file you edited:\n" + "\n".join(f"- {problem}" for problem in found)


def _overlap(root, entry, paths, in_subagent):
    """Record the edits and warn both sides, once per file, when another session works on the same ones."""
    registry.add_files(root, entry["key"], paths)
    config = configuration.load(root)
    hours = config["limits"]["abandoned_hours"]
    covered = {}
    if not entry["task"] and gitrepo.is_main_checkout(root):
        import tasks
        covered = {task.get("id"): places for task, places in tasks.taken(gitrepo.main_checkout(root), config["main_branch"])}
    warned, texts = [], []
    for other in registry.entries(root):
        if other["key"] == entry["key"] or other["state"] != "active" or entry["task"] and other["task"] == entry["task"] \
                or not (other["task"] or registry.is_recent(other, hours)):
            continue
        shared = [path for path in paths if f"{other['key']}:{path}" not in entry["warned"]
                  and (path in other["files"] or patterns.matches_any(path, covered.get(other["task"], ())))]
        if not shared:
            continue
        warned += [f"{other['key']}:{path}" for path in shared]
        names = ", ".join(shared[:5])
        if other["task"] in covered:
            texts.append(f"{names} belongs to {_name(other)}. Leave it to that session, or agree with the owner.")
            text = f"{_name(entry)} has worked on {names} in the main checkout, which your task covers. It was told to leave it."
        else:
            texts.append(f"{names} was also changed by {_name(other)}. Keep the edit small or leave this file to that session; "
                         "whoever finishes second has to merge both.")
            text = (f"{_name(entry)} has now changed {names}, which you changed too. The first to finish merges; the other "
                    "brings main in with python harness sync and settles the difference.")
        registry.send(root, entry["key"], [other["key"]], text)
    if not texts:
        return None
    registry.update(root, entry["key"], warned=entry["warned"] + warned)
    if in_subagent:
        registry.send(root, entry["key"], [entry["key"]], "\n".join(texts))
    return "\n".join(texts)


def _name(entry):
    return f'the session "{entry["title"]}"' + (f" on {entry['task']}" if entry["task"] else "")


def _inbox(root, entry):
    texts = registry.receive(root, entry["key"])
    return ["Messages from other sessions:\n" + "\n".join(f"- {text}" for text in texts)] if texts else []


def _usage(root, entry, payload, announce=True):
    """Store how full the context is; returns the warning that is due."""
    import usage
    size = (payload.get("context_window") or {}).get("context_window_size") or entry["context_window_size"]
    settings = configuration.load(root)["context"]
    measured = usage.measure(payload.get("transcript_path"), size, settings)
    values = {"context_window_size": size}
    message = None
    if measured:
        values["context_share"] = round(measured["share"], 4)
        if announce:
            message, values["context_reported"] = usage.announcement(measured, entry["context_reported"], settings,
                                                                     leads=registry.leads(entry))
    if any(entry[key] != value for key, value in values.items()):
        registry.update(root, entry["key"], **values)
    return message


HANDLERS = {
    "sessionstart": _session_start,
    "userpromptsubmit": _user_prompt,
    "pretooluse": _before_tool,
    "posttooluse": _after_tool,
    "stop": _stop,
}
