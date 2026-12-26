"""Categories and their sessions: numbers, titles and briefs of new ones, the hand-off of a full one, new categories."""

import json
import os
from datetime import datetime

import config as configuration
import documents
import gitrepo
import launch
import registry
import tasks
import workspace
from errors import HarnessError
from project import Change, Project


NOTE_LENGTH = 1000


def open_session(root, category_name, identifier=None, document=None, topic=None, force=False, after=None):
    """Reserve the next number. Returns (its key, arguments for the app's start_session, warnings, tasks without overlap)."""
    project = Project.load(gitrepo.main_checkout(root))
    category = configuration.find_category(project.config, category_name)
    _refuse_from_elsewhere(root, project.config, category, identifier, document, topic, after)
    if category["kind"] == "implementation":
        if document or after:
            raise HarnessError("a task session continues a task, not a document or a note",
                               "drop --document and --after, use --task <ID>")
        return _open_task(root, project, category, identifier, topic, force)
    if identifier:
        raise HarnessError(f"{category['name']} is a category other than {configuration.task_category(project.config)}, it takes no task",
                           open_command(configuration.task_category(project.config), identifier))
    return *_open_discovery(root, project, category, document, topic, after), [], []


def _refuse_from_elsewhere(root, config, category, identifier, document, topic, after):
    """In the desktop app a session stands for good under the one that started it, so only its category may start it.

    In the terminal nothing nests. A caller that may be the session of the category itself is let through.
    """
    if not os.environ.get("CLAUDE_CODE_HOST_SESSION_ID"):  # only the desktop app sets it
        return
    entry = registry.of_claude_session(root, os.environ.get("CLAUDE_CODE_SESSION_ID"))
    if entry is None:
        return
    name = category["name"]
    led = _led_category(config, entry) if entry["number"] is None else None
    if led and led["name"] == name:
        return
    leader = any(other["state"] == "active" and other["number"] is None and other["key"] != entry["key"]
                 and _led_category(config, other) == category for other in registry.entries(root))
    placed = led or entry["number"] is not None or entry.get("leads") == MAIN
    if not placed and not leader:
        return
    if category["kind"] == "implementation":
        words = f"take the task {identifier}" if identifier else "take the next task"
    elif document or after:
        words = f"go on with {document or 'the note of ' + after}"
    else:
        words = f"start a session about {topic or '...'}"
    fix = "" if leader else f'start the category session "{name}" first, as the skill category-session says; then '
    fix += (f'pass the request to the session "{name}" with SendMessage: {words}. Then tell the owner to click the card '
            f'that waits in "{name}"')
    if not placed:
        fix += f". If this is that session, the owner writes here: You are the category session {name}."
    raise HarnessError(f'in the desktop app only the category session "{name}" opens a session of {name}: started from '
                       "here, it would stand in the wrong place for good", fix)


def _date(config):
    return datetime.now().strftime(config["date_format"])


def _open_discovery(root, project, category, document, topic, after):
    earlier = registry.get(root, after) if after else None
    if after and not (earlier and earlier.get("note")):
        raise HarnessError(f"the session {after} left no note", "python harness session list")
    if document:
        found = project.documents.get(document.replace("\\", "/"))
        if found is None or found.kind != "discovery":
            raise HarnessError(f"{document} is not a discovery document of the main branch",
                               f"give its path, such as {documents.EXAMPLE}")
        document = found.path

    def build(entries):
        number = max((entry["number"] for entry in entries if entry["category"] == category["name"]), default=0) + 1
        return registry.new_entry(f"{documents.slugify(category['name'])}-{number}",
                                  f"{category['name']} {number} ({_date(project.config)})", number=number,
                                  category=category["name"], state="opened", document=document)

    entry = registry.create_numbered(root, build)
    lines = [f"You are the session \"{entry['title']}\" of the project {project.config['name']}.",
             f"1. Run `python harness brief --session {entry['key']}`.",
             f"2. Read `{document}` and continue it: an earlier session reached its context limit there."
             if document else "2. Before writing, run `python harness where \"<fact>\"`: one topic has one place."]
    if topic:
        lines.append(f"3. Topic: {topic}")
    if earlier:
        lines.append(f"{4 if topic else 3}. Go on from the note of the session \"{earlier['title']}\", which reached its "
                     f"context limit:\n\n{earlier['note']}")
    lines += ["", "You work freely in the main checkout: talk with the owner, research, write documents and make whatever "
              "files the topic needs. Commit them by path at any time, also while tasks run; only files that a running "
              "task covers are refused. Building the features of the product is the job of the category "
              f"{configuration.task_category(project.config)}. "
              f"A new document is made with `python harness discovery new --category \"{category['name']}\" "
              "--title \"...\" --summary \"...\"`. Ideas that are ready to build become tasks "
              "with `python harness task new --from <document>`; not every session ends in tasks.", _RULES, _HAND_OFF]
    return _start_arguments(root, project, entry, lines, False, project.config["main_branch"],
                            f"A numbered session of the category {category['name']}. It works freely in the main "
                            "checkout; its result is documents and other files.")


_RULES = "The rules of the project are in `.claude/rules/harness.md`."
_HAND_OFF = ("When the harness announces the context limit, write the state into the document or the task, commit, run "
             "`python harness session handoff` and do what it prints.")


def _open_task(root, project, category, identifier, topic, force):
    if identifier is None:
        ready = tasks.ready(root, project)
        if not ready:
            raise HarnessError("no planned task can start now", "python harness next")
        identifier = ready[0].get("id")
    task = project.task(identifier, "planned", "in-progress", "blocked")
    waiting = tasks.unfinished_dependencies(project, task)
    if task.folder == "planned" and waiting:
        raise HarnessError(f"{identifier} waits for {', '.join(waiting)}", "python harness next")
    if task.folder == "blocked":
        raise HarnessError(f"{identifier} is blocked: {task.get('reason')}",
                           f"once the reason is gone: python harness task unblock {identifier}")
    hours = project.config["limits"]["abandoned_hours"]
    continued = task.folder == "in-progress"
    digits = identifier.split("-")[1]

    def build(entries):
        holder = next((entry for entry in entries if entry["task"] == identifier
                       and entry["state"] in registry.RUNNING and registry.is_recent(entry, hours)), None)
        if holder and not force:
            raise HarnessError(f'{identifier} already has the session "{holder["title"]}"',
                               "run python harness session handoff there; if that session is gone, add --force")
        earlier = [entry["number"] for entry in entries
                   if entry["key"].startswith(f"task-{digits}") and entry["number"]]
        number = max(earlier, default=0) + 1
        name = digits if number == 1 else f"{digits}-{number}"
        return registry.new_entry(f"task-{name}", f"Task {name} ({_date(project.config)})", number=number,
                                  category=category["name"], task=identifier, state="opened")

    entry = registry.create_numbered(root, build)
    warnings, _ = tasks.overlaps(root, project, task)
    free = tasks.alternatives(root, project, task) if warnings else []
    claim = f"python harness task claim {identifier}{' --resume' if continued else ''}"
    lines = [f"You are the session \"{entry['title']}\" of the project {project.config['name']}. "
             f"Your task is {identifier}: {task.get('title')}.",
             f"1. Run `python harness brief --session {entry['key']}`.",
             f"2. Run `{claim}`." + (" It takes the task over from an earlier session; Progress in the task file says "
                                     "where to go on." if continued else ""),
             f"3. Run `python harness context {identifier}` and read what it lists.",
             "4. Do the steps in this worktree, commit as you go, and tick them with `python harness task progress`.",
             f"5. Finish with `python harness task complete {identifier} --result \"<what changed>\"`: it runs the "
             "checks and merges."]
    if topic:
        lines.append(f"Note from the owner: {topic}")
    lines += ["", _RULES, _HAND_OFF]
    source = task.get("branch") if continued and gitrepo.branch_exists(root, task.get("branch")) \
        else project.config["main_branch"]
    started = _start_arguments(root, project, entry, lines, True, source,
                            f"A session that carries out one task of the plan, {identifier}. The task file and the "
                            "knowledge pages hold everything it needs.")
    return *started, warnings, free


def _start_arguments(root, project, entry, lines, use_worktree, source_branch, background):
    """(key of the session, arguments). The prompt is kept, for `session prompt` prints it in the new session."""
    prompt = "\n".join(lines).strip()
    registry.update(root, entry["key"], prompt=prompt)
    return entry["key"], {
        "title": entry["title"], "prompt": prompt,
        "background": f"{background} The project {project.config['name']} keeps its state in files owned by "
                      "`python harness`; .claude/rules/harness.md explains the rules.",
        "use_worktree": use_worktree, "source_branch": source_branch}


# Hand-off

def handoff(root, key=None, document=None, note=None):
    """Check that the state is written down and end the session. Returns {"message", "command", "leads"}.

    The main session and a category session have no state: they reserve a successor with the same job.
    """
    entry = registry.get(root, key) if key else registry.identify(root)
    if entry is None:
        raise HarnessError("the harness does not know this session",
                           "python harness session list, then: python harness session handoff --session <key>")
    if note and len(note) > NOTE_LENGTH:
        raise HarnessError(f"the note has {len(note)} characters, the limit is {NOTE_LENGTH}",
                           "write a document: python harness discovery new --help")
    project = Project.load(gitrepo.main_checkout(root))
    branch = gitrepo.current_branch(root)
    held = [task.get("id") for task in project.of_kind("task", "in-progress", "blocked")
            if branch and task.get("branch") == branch]
    if note and (held or entry["task"]):
        raise HarnessError("the state of a task goes into the task, not into a note",
                           f"python harness task progress {(held or [entry['task']])[0]} --text \"<state>\"")
    if held:
        place, command = _check_task(root, project, held[0])
    elif entry["task"] and entry["state"] == "finished" and not registry.leads(entry):
        raise HarnessError(f"{entry['task']} is finished, there is nothing to hand off", "close this session")
    elif entry["task"] and not registry.leads(entry):
        raise HarnessError(f"{entry['task']} is not claimed by this branch, there is no state to hand off",
                           f"python harness task claim {entry['task']}")
    elif registry.leads(entry) and not document:
        return _hand_over_the_lead(root, project, entry, note)
    else:
        place, command = _check_document(root, project, entry, document, note)
    registry.update(root, entry["key"], state="handed-off", note=note)
    return {"message": f'"{entry["title"]}" reached its context limit and stopped. The state is in {place}. '
                       f"Category session: start the next one with `{command}`.",
            "command": command, "leads": False}


def job_of(config, entry):
    """The job of the main session or a category session in one sentence, or None for any other session."""
    if not registry.leads(entry):
        return None
    category = _led_category(config, entry)
    if category:
        return (f"category session of {category['name']}. Start its numbered sessions and pass on their results, as the "
                "skill category-session says. Do none of their work here, and wait for the owner")
    if entry.get("leads") == MAIN:
        return "main session: overview, questions about the project, new categories. No code is written here"
    return None


MAIN = "main session"


def _led_category(config, entry):
    names = {name.strip().casefold() for name in (entry.get("leads"), entry["title"]) if name}
    return next((category for category in config["categories"] if category["name"].casefold() in names), None)


def _hand_over_the_lead(root, project, entry, note):
    config = project.config
    category = _led_category(config, entry)
    unnamed = entry["title"] in (entry["branch"], "Terminal")
    title = category["name"] if category else config["name"] if unnamed and config["name"] else entry["title"]
    following = registry.get(root, entry["successor"]) if entry.get("successor") else None
    if following is None or following["state"] != "opened":
        stem = f"category-{documents.slugify(title)}" if category else "main"
        kind = f'the category session "{title}"' if category else "the main session"

        def build(entries):
            keys, number = {other["key"] for other in entries}, 2
            while f"{stem}-{number}" in keys:
                number += 1
            key = f"{stem}-{number}"
            lines = [f"You are {kind} of the project {config['name']}. You go on for one that has stopped.",
                     f"1. Run `python harness brief --session {key}`: it says what your job is and how the project stands.",
                     "2. Load the skill category-session and wait for the owner."]
            lines += [f"The session before left this note:\n\n{note}"] if note else []
            left = sorted(set(entry["files"]) & set(gitrepo.changed_paths(project.root)))
            lines += [f"It changed these files and did not commit them: {', '.join(left)}"] if left else []
            lines += ["", _RULES]
            return registry.new_entry(key, title, state="opened", leads=title if category else MAIN, prompt="\n".join(lines))

        following = registry.create_numbered(root, build)
    registry.update(root, entry["key"], state="handed-off", successor=following["key"])
    prompt = launch.first_prompt(following["key"])
    if category:
        starter = f'Session of the category "{category["parent"]}"' if category["parent"] else "Main session"
        message = (f'The category session "{title}" has stopped; nothing is lost. {starter}: start '
                   f'the next one with start_session, title "{title}", use_worktree false, prompt "{prompt}". If no session '
                   "does it, the owner opens a new session in the project folder and sends it that prompt.")
    else:
        message = ("The main session has stopped; nothing is lost. Please open a new session in the "
                   f'project folder and send it this: "{prompt}"')
    return {"message": message, "command": launch.owner_line(project.root, title, following["key"]), "title": title,
            "prompt": prompt, "leads": True}


def _check_task(root, project, identifier):
    task, here = tasks.owned(root, identifier)
    fix = (f"python harness task progress {identifier} "
           "--title \"<what was done>\" --text \"<done; state of the work; next action; open questions>\"")
    left = gitrepo.changed_paths(root)
    if left:
        raise HarnessError(f"uncommitted files would be lost: {', '.join(left[:10])}", "commit them first")
    if (task.section("Progress") or "").strip() in ("", documents.NO_PROGRESS):
        raise HarnessError(f"Progress of {identifier} is empty", fix)
    written = gitrepo.output(root, "log", "-1", "--format=%H", "--", task.path)
    newer = gitrepo.output(root, "rev-list", "--count", "--no-merges", f"{written}..HEAD",
                           f"^{project.config['main_branch']}")
    if newer != "0":
        raise HarnessError(f"{newer} commits are newer than Progress of {identifier}", fix)
    return (f"{identifier}, section Progress, on branch {task.get('branch')}",
            open_command(configuration.task_category(project.config), identifier))


def _check_document(root, project, entry, document, note):
    written = [document.replace("\\", "/")] if document else \
        [path for path in entry["files"] if documents.kind_of(path) == "discovery" and path in project.documents]
    if note and written:
        raise HarnessError(f"this session has written {written[-1]}", "put the state there, commit and leave --note out")
    if note:
        return "a note", open_command(entry["category"], after=entry["key"])
    if not written:
        raise HarnessError("this session has written no discovery document",
                           "say in a few sentences what is settled and what is open: python harness session handoff --note "
                           '"<state>"; or name the document with --document <path>')
    path = written[-1]
    if path not in project.documents or documents.kind_of(path) != "discovery":
        raise HarnessError(f"{path} is not a discovery document", f"give its path, such as {documents.EXAMPLE}")
    main_root = project.root
    left = [name for name in written if name in gitrepo.changed_paths(main_root)]
    if left:
        raise HarnessError(f"not committed yet: {', '.join(left)}",
                           f'git commit -m "<what changed>" -- {" ".join(_quoted(name) for name in left)}')
    moment = gitrepo.output(main_root, "log", "-1", "--format=%cI", "--", path)
    if datetime.fromisoformat(moment.replace("Z", "+00:00")) < datetime.fromisoformat(entry["started"]):
        raise HarnessError(f"{path} was not changed in this session", "write the state into it and commit")
    category = entry["category"] or project.category_of(project.documents[path])
    return path, open_command(category, document=path)


def _quoted(text):
    return f'"{text}"' if " " in text else text


def open_command(category, identifier=None, document=None, topic=None, after=None):
    """The command that opens such a session."""
    options = (("--category", category), ("--task", identifier), ("--document", document), ("--topic", topic),
               ("--after", after))
    return "python harness session open " + " ".join(f"{name} {_quoted(value)}" for name, value in options if value)


def prompt_of(root, key):
    entry = registry.get(root, key)
    if entry is None or not entry.get("prompt"):
        raise HarnessError(f"no session {key} was opened", "python harness session list")
    return entry["prompt"]


# Categories

def add_category(root, name, parent=None):
    """Register a discovery category in harness.json on the main branch."""
    def build(project):
        names = {documents.slugify(category["name"]) for category in project.config["categories"]}
        if not documents.slugify(name):
            raise HarnessError("a category needs a name with letters or digits")
        if documents.slugify(name) in names:
            raise HarnessError(f'a category "{name}" exists already')
        category = {"name": name, "kind": "discovery",
                 "parent": configuration.find_category(project.config, parent)["name"] if parent else None}
        # Only what the file says is written back; defaults stay out of it.
        given = json.loads((project.root / configuration.FILE_NAME).read_text(encoding="utf-8-sig"))
        given["categories"] = [*project.config["categories"], category]
        change = Change(writes={configuration.FILE_NAME: json.dumps(given, indent=2, ensure_ascii=False) + "\n"})
        return change, f"Category: {name}", category

    return workspace.commit_state(root, build)
