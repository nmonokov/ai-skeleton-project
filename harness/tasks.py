"""The life of a task, except its completion."""

import copy

import config as configuration
import documents
import gitrepo
import patterns
import references
import registry
import store
import workspace
from documents import Document
from errors import HarnessError
from headers import HeaderError
from project import Change, Project


def file_name(identifier, title):
    slug = documents.slugify(title)
    return f"{identifier}-{slug}.md" if slug else f"{identifier}.md"


def moved(task, folder):
    """Put the task into another status folder. Returns the old path."""
    old = task.path
    task.path = documents.place("tasks", folder, old.rsplit("/", 1)[1])
    return old


def new(root, title, domain, kind, sections, milestone="", depends_on=(), fixes=(), touches=(), source=None):
    """File a planned task. `source` is the discovery document it was cut from."""
    def build(project):
        identifier = project.next_id("task")
        task = Document("task", documents.place("tasks", "planned", file_name(identifier, title)), {
            "id": identifier, "title": title, "domain": domain, "kind": kind, "milestone": milestone,
            "depends_on": list(depends_on), "fixes": list(fixes), "touches": list(touches), "created": store.now(),
        }, sections)
        change = Change()
        if source:
            document = copy.deepcopy(_discovery_document(project, source))
            document.headers["tasks"] = [*document.get("tasks"), identifier]
            if document.get("status") == "absorbed":  # there is something to build in it again
                document.headers["status"] = "refined"
            change.put(document)
            _name_in_context(task, document)
        change.put(task)
        return change, f"{identifier} planned: {title}", {"id": identifier, "path": task.path}

    return workspace.commit_state(root, build)


def _name_in_context(task, document):
    if document.path not in {entry.path for entry in references.context(task)}:
        task.set_section("Context", f"- {references.link_to(document)}\n{task.section('Context') or ''}")
        task.sections = _in_order(task.sections)


def absorb(project, change, identifier):
    """Mark the discovery documents whose last task ends with this change. Returns their paths.

    A draft is left alone: it may still be cut into more tasks.
    """
    after = project.with_change(change)
    paths = []
    for document in after.of_kind("discovery"):
        states = {task.folder for task in map(after.find, document.get("tasks")) if task}
        if (identifier in document.get("tasks") and document.get("status") == "refined"
                and "completed" in states and not states & set(documents.UNFINISHED)):
            document.headers["status"] = "absorbed"
            change.put(document)
            paths.append(document.path)
    return paths


def _discovery_document(project, source):
    path = source.replace("\\", "/").removeprefix("./")
    found = project.documents.get(path) or project.documents.get(documents.place("discovery", f"{path}.md"))
    if found is None or found.kind != "discovery":
        raise HarnessError(f"{source} is not a discovery document of the main branch",
                           f"give its path, such as {documents.EXAMPLE}; a new document must be committed first")
    return found


def make_sections(body, goal, context, details, steps, acceptance):
    """Sections from Markdown text, completed by the single values."""
    preamble, sections = documents.split_sections(body or "")
    if preamble:
        raise HarnessError("the body has text before its first section", "start it with `## Goal`")
    draft = Document("task", "", {}, sections)
    if goal:
        draft.set_section("Goal", goal)
    if context:
        draft.set_section("Context", "\n".join(f"- {item}" for item in context))
    if details:
        draft.set_section("Details", "\n".join(f"- {item}" for item in details))
    if steps:
        draft.set_section("Steps", "\n".join(f"- [ ] {item}" for item in steps))
    if acceptance:
        draft.set_section("Acceptance", "\n".join(f"- [ ] {item}" for item in acceptance))
    return _in_order(draft.sections)


def _in_order(sections):
    order = documents.SECTIONS["task"]
    return sorted(sections, key=lambda pair: order.index(pair[0]) if pair[0] in order else len(order))


def owned(root, identifier=None):
    """(task as this worktree has it, its project) of the running task of this branch.

    The main branch decides who holds a task; the worktree has the text.
    """
    branch = gitrepo.current_branch(root)
    main = Project.load(gitrepo.main_checkout(root))
    held = [task for task in main.of_kind("task", "in-progress", "blocked") if branch and task.get("branch") == branch]
    if identifier:
        task = main.task(identifier, "in-progress", "blocked")
        if task.get("branch") != branch:
            raise HarnessError(f"{identifier} is held by branch {task.get('branch')}, this is {branch}",
                               f"work in that branch, or take it over: python harness task claim {identifier} --resume")
    elif not held:
        raise HarnessError(f"branch {branch} holds no task", "python harness task claim <ID>")
    else:
        identifier = held[0].get("id")
    here = Project.load(root)
    task = here.find(identifier)
    if task is None or task.folder != main.find(identifier).folder:
        raise HarnessError(f"this worktree does not have the current state of {identifier}", "python harness sync")
    return copy.deepcopy(task), here


# Claiming

def claim(root, identifier, resume=False, force=False):
    """Returns ({"id", "path", "warnings", "alternatives"}, notes)."""
    branch = _working_branch(root)

    def build(project):
        hours = project.config["limits"]["abandoned_hours"]
        task = project.task(identifier)
        for other in project.of_kind("task", "in-progress", "blocked"):
            if other.get("branch") == branch and other.get("id") != identifier:
                raise HarnessError(f"branch {branch} already holds {other.get('id')}; one branch carries one task",
                                   f"finish that task, or claim {identifier} in a new worktree")
        if resume:
            _check_resume(root, project, task, branch, hours, force)
        else:
            _check_free(project, task)
            task.headers["started"] = store.now()
            task.set_section("Progress", documents.NO_PROGRESS)
        old = moved(task, "in-progress")
        task.headers["branch"] = branch
        warnings, receivers = overlaps(root, project, task)
        change = Change()
        change.put(task, old)
        result = {"id": identifier, "path": task.path, "warnings": warnings, "receivers": receivers,
                  "alternatives": alternatives(root, project, task) if warnings else []}
        return change, f"{identifier} {'continued' if resume else 'started'}: {task.get('title')}", result

    main = Project.load(gitrepo.main_checkout(root))
    held = main.find(identifier)
    if resume and held and held.folder == "in-progress" and held.get("branch") == branch:
        result, notes = {"id": identifier, "path": held.path, "warnings": [], "receivers": [], "alternatives": []}, []
        notes = workspace.bring_in(root, main.config["main_branch"])
    else:
        result, notes = workspace.commit_state(root, build)
    entry = registry.identify(root, task=identifier, create=True)
    registry.update(root, entry["key"], task=identifier, state="active",
                    category=entry["category"] or configuration.task_category(main.config))
    title = main.find(identifier).get("title") if held else ""
    registry.send(root, entry["key"], [key for key in result.pop("receivers") if key != entry["key"]],
                  f"{identifier} ({title}) was started on branch {branch} and overlaps with your task. "
                  "The first to finish merges; the other brings main in with: python harness sync")
    return result, notes


def _working_branch(root):
    branch = gitrepo.current_branch(root)
    main_branch = configuration.load(root)["main_branch"]
    if branch is None:
        raise HarnessError("HEAD is detached; a task needs its own branch", "git switch -c <branch>")
    if branch == main_branch:
        raise HarnessError(f"a task is not worked on in {main_branch}",
                           "start a session with its own worktree: python harness session open --category Tasks")
    return branch


def _check_free(project, task):
    identifier = task.get("id")
    if task.folder == "in-progress":
        raise HarnessError(f"{identifier} is already in progress on branch {task.get('branch')}",
                           f"python harness next, or take it over: python harness task claim {identifier} --resume")
    if task.folder == "blocked":
        raise HarnessError(f"{identifier} is blocked: {task.get('reason')}",
                           f"once the reason is gone: python harness task unblock {identifier}")
    if task.folder != "planned":
        raise HarnessError(f"{identifier} is {task.folder}", "python harness next")
    waiting = unfinished_dependencies(project, task)
    if waiting:
        raise HarnessError(f"{identifier} waits for {', '.join(waiting)}", "python harness next")


def unfinished_dependencies(project, task):
    needed = ((identifier, project.find(identifier)) for identifier in task.get("depends_on"))
    return [identifier for identifier, found in needed if found is None or found.folder != "completed"]


def _check_resume(root, project, task, branch, hours, force):
    identifier, previous = task.get("id"), task.get("branch")
    if task.folder != "in-progress":
        raise HarnessError(f"{identifier} is {task.folder}, there is nothing to continue",
                           f"python harness task {'unblock' if task.folder == 'blocked' else 'claim'} {identifier}")
    holder = next((entry for entry in registry.running(root, hours) if entry["task"] == identifier
                   and entry["state"] == "active" and entry["branch"] == previous), None)
    if holder and not force:
        raise HarnessError(f'{identifier} is still being worked on in the session "{holder["title"]}"',
                           "run python harness session handoff there; if that session is gone, add --force")
    if not gitrepo.branch_exists(root, previous):
        if not force:
            raise HarnessError(f"the previous branch {previous} does not exist here, its work would be lost",
                               f"git fetch origin {previous}:{previous}; to continue without it, add --force")
    elif not gitrepo.is_ancestor(root, previous, "HEAD"):
        raise HarnessError(f"branch {branch} does not contain the work of {previous}", f"git merge {previous}")
    for tree in gitrepo.worktrees(root):
        if tree["branch"] == previous and tree["path"].exists() and not force:
            left = gitrepo.changed_paths(tree["path"])
            if left:
                raise HarnessError(f"{tree['path']} has uncommitted work of this task: {', '.join(left[:5])}",
                                   f"commit it there and run git merge {previous} here; to leave it, add --force")


# Overlaps

def overlaps(root, project, task):
    """(warnings, keys of the sessions to tell) about running tasks that touch the same things."""
    warnings, receivers = [], []
    sessions = [entry for entry in registry.running(root, project.config["limits"]["abandoned_hours"])
                if entry["task"] and entry["task"] != task.get("id")]
    for other in project.of_kind("task", "in-progress"):
        if other.get("id") == task.get("id"):
            continue
        reasons = _common_ground(project, task, other, sessions)
        if reasons:
            warnings.append(f"overlaps with {other.get('id')} ({other.get('title')}): {'; '.join(reasons)}")
            receivers += [entry["key"] for entry in sessions if entry["task"] == other.get("id")]
    return warnings, receivers


def _common_ground(project, task, other, sessions):
    reasons = [f"both touch {mine}" if mine == theirs else f"{mine} meets {theirs}"
               for mine in task.get("touches") for theirs in other.get("touches")
               if patterns.overlap(mine, theirs, project.files)]
    edited = sorted({path for entry in sessions if entry["task"] == other.get("id") for path in entry["files"]
                     if patterns.matches_any(path, task.get("touches"))})
    if edited:
        reasons.append(f"it has already edited {', '.join(edited[:5])}")
    if task.get("domain") == other.get("domain"):
        reasons.append(f'same domain "{task.get("domain")}"')
    return reasons


def taken(root, main_branch):
    """[(task, path patterns)] of the tasks in progress: what each covers by `touches` or has really changed."""
    result = []
    everything = registry.entries(root)
    for path in sorted((root / documents.place("tasks", "in-progress")).glob("*.md")):
        try:
            task = documents.parse(path.relative_to(root).as_posix(), path.read_text(encoding="utf-8-sig"))
        except (HeaderError, OSError):
            continue
        changed = {name for entry in everything if entry["task"] == task.get("id") for name in entry["files"]}
        if gitrepo.branch_exists(root, task.get("branch")):
            changed.update(gitrepo.names(root, "diff", "--name-only", "-z", "--no-renames",
                                         f"{main_branch}...{task.get('branch')}"))
        result.append((task, [*task.get("touches"), *sorted(changed - set(documents.GENERATED))]))
    return result


def ready(root, project):
    """Planned tasks that can start now: nothing to wait for and no session opened for them."""
    opened = {entry["task"] for entry in registry.running(root, project.config["limits"]["abandoned_hours"])}
    planned = sorted(project.of_kind("task", "planned"), key=lambda task: task.get("id"))
    return [task for task in planned
            if task.get("id") not in opened and not unfinished_dependencies(project, task)]


def alternatives(root, project, task):
    return [f"{other.get('id')} ({other.get('title')})" for other in ready(root, project)
            if other.get("id") != task.get("id") and not overlaps(root, project, other)[0]][:3]


# Other changes of state

def progress(root, identifier, text, steps=(), acceptance=(), title=None):
    """Overwrite Progress, tick entries and commit the task file on the task's branch.

    Without `title` the commit is named after what was ticked, or after the first sentence of the text.
    """
    task, here = owned(root, identifier)
    for name, numbers in (("Steps", steps), ("Acceptance", acceptance)):
        count = len(documents.checkboxes(task.section(name)))
        wrong = [number for number in numbers if not 1 <= number <= count]
        if wrong:
            raise HarnessError(f'"{name}" has {count} entries, there is no number {wrong[0]}')
        if numbers:
            task.set_section(name, documents.tick(task.section(name), numbers))
    if text:
        task.set_section("Progress", text)
    change = Change()
    change.put(task)
    workspace.refuse_new_errors(here, here.with_change(change))
    workspace.apply(root, change)
    if task.path in gitrepo.changed_paths(root):
        ticked = [documents.checkboxes(task.section(name))[number - 1][1].rstrip(".")
                  for name, numbers in (("Steps", steps), ("Acceptance", () if steps else acceptance)) for number in numbers]
        what = documents.headline(title or ", ".join(ticked) or text)
        workspace.commit_paths(root, [task.path], f"{task.get('id')}: {what}")
    registry.identify(root, task=task.get("id"))
    return {"id": task.get("id"), "path": task.path}, []


def block(root, identifier, reason):
    def build(project):
        task = project.task(identifier, "planned", "in-progress")
        old = moved(task, "blocked")
        task.headers["reason"] = reason
        if task.section("Progress") is None:
            task.set_section("Progress", documents.NO_PROGRESS)
        change = Change()
        change.put(task, old)
        return change, f"{identifier} blocked: {documents.headline(reason)}", {"id": identifier, "path": task.path}

    return workspace.commit_state(root, build)


def unblock(root, identifier):
    def build(project):
        task = project.task(identifier, "blocked")
        old = moved(task, "in-progress" if task.get("branch") else "planned")
        del task.headers["reason"]
        if task.folder == "planned":
            task.remove_section("Progress")
        change = Change()
        change.put(task, old)
        return change, f"{identifier} unblocked: {task.get('title')}", {"id": identifier, "path": task.path}

    return workspace.commit_state(root, build)


def release(root, identifier, force=False):
    """Give a claimed task back to the plan."""
    def build(project):
        task = project.task(identifier, "in-progress")
        _refuse_foreign(root, project, task, force)
        branch = task.get("branch")
        old = moved(task, "planned")
        for key in ("branch", "started"):
            task.headers.pop(key, None)
        task.remove_section("Progress")
        change = Change()
        change.put(task, old)
        return change, f"{identifier} back in the plan: {task.get('title')}", {"id": identifier, "path": task.path, "branch": branch}

    return _leave_task(root, identifier, build)


def cancel(root, identifier, reason, force=False):
    def build(project):
        task = project.task(identifier, "planned", "in-progress", "blocked")
        _refuse_foreign(root, project, task, force)
        waiting = [other.get("id") for other in project.of_kind("task", "planned", "blocked", "in-progress")
                   if identifier in other.get("depends_on")]
        if waiting:
            raise HarnessError(f"{', '.join(waiting)} depends on {identifier}",
                               f"remove {identifier} from their depends_on, or cancel them first")
        old = moved(task, "canceled")
        task.headers.update(reason=reason, finished=store.now())
        task.remove_section("Progress")
        change = Change()
        change.put(task, old)
        absorb(project, change, identifier)
        return change, f"{identifier} canceled: {documents.headline(reason)}", {"id": identifier, "path": task.path, "branch": task.get("branch")}

    return _leave_task(root, identifier, build)


def _leave_task(root, identifier, build):
    result, notes = workspace.commit_state(root, build)
    for entry in registry.entries(root):
        if entry["task"] == identifier and entry["state"] in registry.RUNNING:
            registry.update(root, entry["key"], task=None)
    branch = result.pop("branch")
    if branch:
        # The branch keeps its own Progress, so merging main there would conflict. It is done with this task.
        notes = [note for note in notes if not note.startswith("note:")]
        notes.append(f"note: branch {branch} keeps its commits; take the next task in a new worktree")
    return result, notes


def _refuse_foreign(root, project, task, force):
    if force or not task.get("branch") or task.get("branch") == gitrepo.current_branch(root):
        return
    holder = next((entry for entry in registry.running(root, project.config["limits"]["abandoned_hours"])
                   if entry["task"] == task.get("id") and entry["state"] == "active"), None)
    if holder:
        raise HarnessError(f'{task.get("id")} is being worked on in the session "{holder["title"]}"',
                           "agree with that session first, then add --force")


def split(root, identifier, title, goal, steps, acceptance, new_acceptance, details=()):
    """Move steps of a task into a new planned task that waits for it."""
    main = Project.load(gitrepo.main_checkout(root))
    in_plan = main.task(identifier, "planned", "in-progress", "blocked").folder == "planned"
    original, here = (main.task(identifier), None) if in_plan else owned(root, identifier)
    kept_steps, moved_steps = _take(original, "Steps", steps)
    kept_acceptance, moved_acceptance = _take(original, "Acceptance", acceptance)
    if not kept_steps or not kept_acceptance:
        raise HarnessError(f"{identifier} would keep no steps or no acceptance", "move fewer entries")
    kept_details, moved_details = _take(original, "Details", details)
    if kept_details:
        original.set_section("Details", "\n".join(kept_details))
    else:
        original.remove_section("Details")
    original.set_section("Steps", "\n".join(kept_steps))
    original.set_section("Acceptance", "\n".join(kept_acceptance))
    change_here = Change()
    change_here.put(original)
    if not in_plan:
        workspace.refuse_new_errors(here, here.with_change(change_here))

    def build(project):
        new_id = project.next_id("task")
        part = Document("task", documents.place("tasks", "planned", file_name(new_id, title)), {
            "id": new_id, "title": title, "domain": original.get("domain"), "kind": original.get("kind"),
            "milestone": original.get("milestone"), "depends_on": [identifier],
            "touches": original.get("touches"), "created": store.now(),
        })
        part.set_section("Goal", goal)
        part.set_section("Context", original.section("Context"))
        if moved_details:
            part.set_section("Details", "\n".join(moved_details))
        part.set_section("Steps", "\n".join(moved_steps))
        part.set_section("Acceptance", "\n".join(
            [*moved_acceptance, *(f"- [ ] {statement}" for statement in new_acceptance)]))
        change = Change()
        change.put(part)
        if in_plan:
            change.put(original)
        return change, f"{new_id} planned: {title}, split from {identifier}", {"id": new_id, "path": part.path}

    result, notes = workspace.commit_state(root, build)
    if not in_plan:
        workspace.apply(root, change_here)
        workspace.commit_paths(root, [original.path], f"{identifier}: move steps to {result['id']}")
    if kept_details and not moved_details:
        notes = [*notes, f"note: Details stayed in {identifier}. Write into {result['id']} what its steps need"]
    return result, notes


def _checkbox_entries(text):
    entries = []
    for line in text.split("\n"):
        if documents.CHECKBOX.match(line) or not entries:
            entries.append(line)
        else:
            entries[-1] += "\n" + line
    return entries


def _take(task, section, numbers):
    """(entries that stay, entries that move), each with what belongs to it."""
    split_up = documents.blocks if section == "Details" else _checkbox_entries
    entries = split_up(task.section(section))
    wrong = [number for number in numbers if not 1 <= number <= len(entries)]
    if wrong:
        raise HarnessError(f'"{section}" has {len(entries)} entries, there is no number {wrong[0]}')
    return ([entry for number, entry in enumerate(entries, 1) if number not in numbers],
            [entry for number, entry in enumerate(entries, 1) if number in numbers])
