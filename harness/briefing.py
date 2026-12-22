"""What a session reads first: the brief, the next step, the reading list of a task."""

import documents
import github
import gitrepo
import references
import registry
import remote
import sessions
import tasks
from config import task_category
from project import Project


def next_step(root, entry=None):
    """{"action", "task", "title", "reason", "command"}; action is continue, resume, claim or none."""
    project = Project.load(gitrepo.main_checkout(root))
    branch = gitrepo.current_branch(root)
    entry = entry or registry.identify(root)
    running = sorted(project.of_kind("task", "in-progress"), key=lambda task: task.get("id"))
    for task in running:
        if branch and task.get("branch") == branch:
            return _step(root, project, "continue", task, "this branch holds it",
                         f"python harness context {task.get('id')}, then go on from Progress in {task.path}")
    own = project.find(entry["task"]) if entry and entry["task"] else None
    if own and own.folder == "planned":
        return _step(root, project, "claim", own, "this session was opened for it")
    if own and own.folder == "in-progress":
        return _step(root, project, "resume", own, "this session was opened to continue it")
    active = {other["task"] for other in registry.running(root, project.config["limits"]["abandoned_hours"])}
    for task in running:
        if task.get("id") not in active:
            return _step(root, project, "resume", task, "no session is working on it any more")
    ready = tasks.ready(root, project)
    if ready:
        return _step(root, project, "claim", ready[0], "the first planned task that is not blocked")
    if not project.of_kind("task", "planned"):
        free = [category["name"] for category in project.config["categories"] if category["kind"] == "discovery"]
        category = free[0] if free else "Discovery"
        busy = ", ".join(f"{len(found)} {folder}" for folder in ("in-progress", "blocked")
                         if (found := project.of_kind("task", folder)))
        return {"action": "none", "task": None, "title": None,
                "command": f'python harness session open --category "{category}" --topic "..."',
                "reason": "nothing is planned" + (f" ({busy})" if busy else "") + "; a discovery finds out what to build"}
    counts = ", ".join(f"{len(project.of_kind('task', folder))} {folder}" for folder in documents.TASK_FOLDERS[:3])
    return {"action": "none", "task": None, "title": None, "command": "python harness task new --help",
            "reason": f"no task can start now ({counts}); planned ones wait for others or have a session already"}


def _step(root, project, action, task, reason, command=None):
    identifier = task.get("id")
    if command is None and gitrepo.current_branch(root) in (None, project.config["main_branch"]):
        command = f'python harness session open --category "{task_category(project.config)}" --task {identifier}'
    elif command is None:
        command = f"python harness task claim {identifier}{' --resume' if action == 'resume' else ''}"
    return {"action": action, "task": identifier, "title": task.get("title"), "reason": reason, "command": command}


def brief(root, key=None, entry=None):
    """The text a new session starts with."""
    entry = entry or registry.identify(root, key=key)
    main = Project.load(gitrepo.main_checkout(root))
    config = main.config
    branch = gitrepo.current_branch(root)
    lines = [f"# {config['name'] or 'Project'}", ""]
    if entry:
        lines.append(f"Session: {entry['title']}" + (f", category {entry['category']}" if entry["category"] else ""))
        job = sessions.job_of(config, entry)
        lines += [f"Job: {job}"] if job else []
    where = "main checkout" if gitrepo.is_main_checkout(root) else "worktree"
    lines.append(f"Checkout: {root} ({where}, branch {branch or 'detached'})")
    missing = github.missing_hooks(root)
    if missing:
        lines.append(f"Git hooks are missing in this clone ({', '.join(missing)}), so commits and pushes are not checked. "
                     f"Run now: {github.INSTALL}")
    step = next_step(root, entry)
    in_discovery = entry and entry["category"] and not entry["task"] and step["action"] != "continue"
    if in_discovery:
        lines.append("Work: free, in the main checkout. Documents and whatever files the topic needs, committed by path. "
                     f"Features of the product are built in the category {task_category(config)}.")
        lines += [f"Taken by {task.get('id')}: {', '.join(task.get('touches'))}"
                  for task in main.of_kind("task", "in-progress") if task.get("touches")]
        if entry["document"]:
            lines.append(f"Document: {entry['document']}")
    elif step["task"]:
        lines += [f"Next: {step['action']} {step['task']} ({step['title']}), {step['reason']}.",
                  f"  {step['command']}"]
    else:
        lines += [f"Next: {step['reason']}.", f"  {step['command']}"]
    lines += ["", "## State", ""]
    for task in main.of_kind("task", "in-progress"):
        lines.append(f"- in progress: {task.get('id')} {task.get('title')} [{task.get('domain')}] "
                     f"on {task.get('branch')}")
    for task in main.of_kind("task", "blocked"):
        lines.append(f"- blocked: {task.get('id')} {task.get('title')}: {task.get('reason')}")
    severe = [issue for issue in main.of_kind("issue", "open") if issue.get("severity") in ("blocking", "severe")]
    lines += [f"- {issue.get('severity')} issue: {issue.get('id')} {issue.get('title')}" for issue in severe[:5]]
    planned, issues = len(main.of_kind("task", "planned")), len(main.of_kind("issue", "open"))
    lines.append(f"- planned: {planned}, open issues: {issues}. Lists: {documents.MASTER}")
    unpushed = remote.unpushed_note(root, config)
    lines += [f"- {unpushed}"] if unpushed else []
    lines += ["", "## Knowledge", "",
              f"{documents.CONTENTS} lists the pages. They are the truth about the project; a chat is not."]
    for domain, summary in config["domains"].items():
        count = sum(page.folder == domain for page in main.of_kind("knowledge"))
        lines.append(f"- {domain} ({count} pages): {summary}")
    lines += ["", 'Find or place a fact: python harness where "<fact>".',
              "Reading list of a task: python harness context <ID>."]
    if entry:
        waiting = registry.receive(root, entry["key"])
        if waiting:
            lines += ["", "## Messages", "", *(f"- {text}" for text in waiting)]
    return "\n".join(lines)


def reading_list(root, identifier):
    """{"task", "first", "open", "second"}: first is read before the work, second only if the pages lack an answer.

    `open` are the open issues of the domain that the task does not fix: it has to know them, not to solve them.
    """
    project = Project.load(root)
    task = project.task(identifier)
    pages = {page.slug: page for page in project.of_kind("knowledge")}
    first = [_item(task, "the task"), *(_reading(project, entry) for entry in references.context(task))]
    linked = [slug for slug in references.targets(task.body()) if slug in pages]
    own = [slug for slug, page in pages.items() if page.folder == task.get("domain")]
    neighbours = {slug.split("/")[0] for start in [*linked, *own]
                  for slug in [start, *references.targets(pages[start].body())]}
    others = [slug for slug, page in pages.items() if page.folder in neighbours]
    reasons = {**{slug: "a domain it links to" for slug in others},
               **{slug: f"domain {task.get('domain')}" for slug in own},
               **{slug: "linked from the task" for slug in linked}}
    named = {item["path"] for item in first}
    first += [_item(pages[slug], reasons[slug]) for slug in dict.fromkeys([*linked, *own, *others])
              if pages[slug].path not in named]
    first += [_item(issue, "fixed by this task") for issue in map(project.find, task.get("fixes")) if issue]
    listed = {item["path"] for item in first}
    history = project.of_kind("task", "completed") + project.of_kind("issue", "closed")
    known, second = ([_item(document, reason(document)) for document in found
                      if document.get("domain") == task.get("domain") and document.path not in listed]
                     for found, reason in ((project.of_kind("issue", "open"), lambda issue: issue.get("severity")),
                                           (history, lambda document: document.folder)))
    return {"task": identifier, "first": first, "open": known, "second": second}


def _reading(project, entry):
    """An entry of Context: a document, a file or files, or a text that names neither."""
    document = project.documents.get(entry.path)
    missing = entry.path and not document and not references.exists(project, entry.path)
    return {"path": entry.path, "title": document.get("title") if document else "",
            "why": "named in Context, does not exist yet" if missing else "named in Context", "note": entry.note}


def _item(document, reason):
    return {"path": document.path, "title": document.get("title"), "why": reason}
