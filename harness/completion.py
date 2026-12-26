"""Completing a task: the gates, then the merge.

Until every gate has passed, the only thing written is the merge of the main branch into the task's branch, so a
refused run can be repeated.
"""

import copy
import hashlib
import json
import subprocess
from pathlib import Path

import config as configuration
import documents
import gitrepo
import patterns
import registry
import remote
import store
import tasks
import validate
import workspace
from errors import HarnessError
from project import Change, Project

ATTEMPTS = 5
SHOWN_OUTPUT = 40


def complete(root, identifier=None, result=None, no_knowledge=None, confirmed=(), report=print):
    task, here = tasks.owned(root, identifier)
    identifier = task.get("id")
    config = here.config
    main_root = gitrepo.main_checkout(root)
    if task.folder == "blocked":
        raise HarnessError(f"{identifier} is blocked: {task.get('reason')}",
                           f"python harness task unblock {identifier}")
    _refuse(identifier, _own_gates(root, task, result))
    confirmed = {path.replace("\\", "/").removeprefix("./") for path in confirmed}
    commit, final, notes = _merge_when_ready(root, main_root, identifier, result, no_knowledge, confirmed, report)
    _tell_sessions(root, main_root, identifier, task.get("title"), config)
    _confirmations_path(root, identifier).unlink(missing_ok=True)
    notes = [*notes, *(f"note: {path} is absorbed, {identifier} was its last task" for path in final["absorbed"])]
    return {"id": identifier, "path": final["path"], "commit": commit}, notes


def _merge_when_ready(root, main_root, identifier, result, no_knowledge, confirmed, report):
    """Bring main in, pass the gates and merge; start over when main moved meanwhile, here or on the remote."""
    config = configuration.load(root)
    main_branch = config["main_branch"]
    tested, online = None, True
    for _ in range(ATTEMPTS):
        if online:
            with workspace.main_lock(root):
                online, notes = remote.update_main(root, config)
        workspace.merge_main(root, main_branch)
        final = _pass_document_gates(root, identifier, result, no_knowledge, confirmed)
        code = _code_fingerprint(root)
        if code != tested:  # state commits move main all the time; only new code needs new checks
            _run_checks(root, config["checks"], report)
            _refuse_uncommitted(root, "the checks left files behind")
            tested = code
        with workspace.main_lock(root):
            if online:
                online, notes = remote.update_main(root, config)
            if gitrepo.is_ancestor(root, main_branch, "HEAD"):
                before = gitrepo.output(main_root, "rev-parse", "HEAD")
                merged = _merge(root, main_root, main_branch, identifier, final)
                state, more = remote.push_main(root, config) if online else ("failed", [])
                if state != "rejected":
                    gitrepo.run(root, "merge", "--quiet", "--ff-only", merged, check=False)
                    return merged[:10], final, notes + more
                remote.take_back(main_root, main_branch, before)
        report(f"{main_branch} moved meanwhile, merging it again")
    raise HarnessError(f"{main_branch} moved {ATTEMPTS} times during the checks", "run the command again")


def _refuse(identifier, failures):
    if failures:
        raise HarnessError(f"{identifier} cannot be completed yet:\n" + "\n".join(f"  - {text}" for text in failures),
                           f"settle these points and run python harness task complete {identifier} again")


def _refuse_uncommitted(root, reason):
    left = gitrepo.changed_paths(root)
    if left:
        raise HarnessError(f"{reason}: {', '.join(left[:10])}", "commit them, delete them or add them to .gitignore")


# Gates

def _own_gates(root, task, result):
    _refuse_uncommitted(root, "there are uncommitted files")
    failures = []
    for name, option in (("Steps", "--step"), ("Acceptance", "--accept")):
        failures += [f'"{name}" {number} is open: {text}. Tick it once it is done: python harness task progress '
                     f'{task.get("id")} {option} {number}'
                     for number, (ticked, text) in enumerate(documents.checkboxes(task.section(name)), 1)
                     if not ticked]
    if not (result or "").strip():
        failures.append('the result is missing: --result "<what changed>", or --result - to read it from stdin')
    return failures


def _pass_document_gates(root, identifier, result, no_knowledge, confirmed):
    """Returns {"change", "path", "absorbed", "title", "headline"}: the final documents, already validated."""
    project = Project.load(root)
    main_branch = project.config["main_branch"]
    changed = set(gitrepo.names(root, "diff", "--name-only", "-z", "--no-renames", main_branch, "HEAD"))
    pages = [page for page in project.of_kind("knowledge") if page.path in changed]
    failures = _knowledge_gate(root, project, identifier, changed, pages, no_knowledge)
    failures += _reference_gate(project, project.find(identifier), changed, confirmed)
    _refuse(identifier, failures)

    change, path, absorbed = _final_documents(root, project, identifier, result, pages, no_knowledge)
    change, after = workspace.with_generated(project, change)
    _refuse(identifier, [str(problem) for problem in validate.errors(after)])
    workspace.refuse_new_errors(project, after)
    return {"change": change, "path": path, "absorbed": absorbed, "title": project.find(identifier).get("title"),
            "headline": documents.headline(result)}


def _knowledge_gate(root, project, identifier, changed, pages, no_knowledge):
    failures = []
    if not pages and not (no_knowledge or "").strip():
        failures.append("no knowledge page was updated. Record what a later session must know "
                        '(python harness where "<fact>" names the page), or say why there is nothing to record: '
                        '--no-knowledge "<reason>"')
    known = store.read_json(_confirmations_path(root, identifier), {})
    for page in project.of_kind("knowledge"):
        sources = _changed_sources(page, changed)
        if sources and page not in pages and known.get(page.slug) != _state_of(root, page, sources):
            failures.append(f"{page.path} describes changed files ({', '.join(sources[:5])}). Read it, then update it "
                            f"or confirm it is still true: python harness kb confirm {page.slug} --task {identifier}")
    return failures


def _changed_sources(page, changed):
    return sorted(path for path in changed if patterns.matches_any(path, page.get("sources")))


def _reference_gate(project, task, changed, confirmed):
    """Documents whose text mentions the task or an issue it fixes. IDs in headers stay true and are left out."""
    own = {task.path, *(issue.path for issue in map(project.find, task.get("fixes")) if issue)}
    subjects = {task.get("id"), *task.get("fixes")}
    live = {document.path for document in project.live()}
    skipped = {*own, *changed, *confirmed, *documents.GENERATED}
    failures = []
    for path, text in sorted(project.texts.items()):
        history = documents.kind_of(path) and path not in live
        if history or path in skipped or path.startswith("harness/"):
            continue
        lines = text.split("\n")
        first = lines.index("---", 1) + 1 if path in project.documents and "---" in lines[1:] else 0
        places = [f"{path}:{number}: {line.strip()}" for number, line in enumerate(lines[first:], first + 1)
                  if subjects & set(documents.ANY_ID.findall(line))]
        if places:
            failures.append(f"this text mentions {' or '.join(sorted(subjects))}:\n      " + "\n      ".join(places)
                            + f"\n    Update it, or confirm it is still true: --confirmed {path}")
    return failures


def confirm_page(root, slug, identifier):
    """Record that a page was read and is still true for the current state of its sources."""
    task, project = tasks.owned(root, identifier)
    page = project.page(slug)
    main_branch = project.config["main_branch"]
    changed = gitrepo.names(root, "diff", "--name-only", "-z", "--no-renames", f"{main_branch}...HEAD")
    sources = _changed_sources(page, changed)
    if not sources:
        raise HarnessError(f"{identifier} has changed no source of {slug}, there is nothing to confirm")
    path = _confirmations_path(root, task.get("id"))
    known = store.read_json(path, {})
    known[slug] = _state_of(root, page, sources)
    store.write_json(path, known)
    return {"slug": slug, "sources": sources}


def _confirmations_path(root, identifier):
    return registry.folder(root) / "confirmations" / f"{identifier}.json"


def _state_of(root, page, sources):
    """Changes when the page or a source changes, which makes an earlier confirmation void."""
    listing = gitrepo.output(root, "ls-tree", "-r", "HEAD", "--", *sources)
    return hashlib.sha256((page.text() + json.dumps(sources) + listing).encode()).hexdigest()


def _code_fingerprint(root):
    entries = gitrepo.names(root, "ls-tree", "-r", "-z", "HEAD")
    code = [entry for entry in entries if not entry.split("\t", 1)[1].startswith(f"{documents.FOLDER}/")]
    return hashlib.sha256("\n".join(code).encode()).hexdigest()


def _run_checks(root, commands, report):
    for command in commands:
        report(f"running: {command}")
        done = subprocess.run(command, shell=True, cwd=root, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, encoding="utf-8", errors="replace")
        if done.returncode:
            tail = "\n".join(done.stdout.rstrip().split("\n")[-SHOWN_OUTPUT:])
            raise HarnessError(f"the check `{command}` failed with exit code {done.returncode}:\n{tail}",
                               "correct the code, commit and run the command again")


# The final state

def _final_documents(root, project, identifier, result, pages, no_knowledge):
    moment = store.now()
    change = Change()
    task = copy.deepcopy(project.find(identifier))
    old = tasks.moved(task, "completed")
    task.headers["finished"] = moment
    task.remove_section("Progress")
    knowledge = ", ".join(f"[[{page.slug}]]" for page in pages) or f"nothing to record: {no_knowledge.strip()}"
    commit = gitrepo.output(root, "rev-parse", "--short", "HEAD")
    task.set_section("Result", f"{result.strip()}\n\nCommits: {task.get('branch')} at {commit}\nKnowledge: {knowledge}")
    change.put(task, old)
    for page in pages:
        if identifier not in page.get("tasks"):
            page = copy.deepcopy(page)
            page.headers["tasks"] = [*page.get("tasks"), identifier]
            change.put(page)
    for issue_id in task.get("fixes"):
        issue = project.find(issue_id)
        if issue and issue.folder == "open":
            closed = copy.deepcopy(issue)
            closed.path = issue.path.replace("/issues/open/", "/issues/closed/")
            closed.headers["closed"] = moment
            closed.set_section("Resolution", f"Fixed by {identifier}.")
            change.put(closed, issue.path)
    return change, task.path, tasks.absorb(project, change, identifier)


def _merge(root, main_root, main_branch, identifier, final):
    """Move the main branch to the finished task. Runs under the lock. Returns the merge commit.

    Both commits are built before anything moves, so an interrupted run leaves the task either open or complete. The
    main checkout then only moves forward, which works even when someone has unrelated files staged there.
    """
    change = final["change"]
    incoming = gitrepo.names(root, "diff", "--name-only", "-z", "--no-renames", main_branch, "HEAD")
    workspace.require_main_ready(main_root, [*incoming, *change.paths])
    finished, tree = gitrepo.commit_unchecked_out(root, change.writes, change.deletes, f"{identifier}: {final['headline']}")
    merged = gitrepo.output(root, "commit-tree", tree, "-p", main_branch, "-p", finished,
                            "-m", f"{identifier} done: {final['title']}")
    remote.discard_generated(main_root)
    gitrepo.run(main_root, "merge", "--quiet", "--ff-only", merged)
    return merged


def _tell_sessions(root, main_root, identifier, title, config):
    own = registry.identify(root, task=identifier)
    running = registry.running(root, config["limits"]["abandoned_hours"])
    receivers = [entry["key"] for entry in running if entry["state"] == "active" and entry["worktree"]
                 and Path(entry["worktree"]) != Path(main_root) and (own is None or entry["key"] != own["key"])]
    registry.send(root, own["key"] if own else "", receivers,
                  f"{config['main_branch']} moved: {identifier} ({title}) was merged. "
                  "Commit your changes and run: python harness sync")
    if own:
        registry.update(root, own["key"], state="finished")
