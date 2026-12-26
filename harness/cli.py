"""The command line of the harness."""

import argparse
import json
import os
import sys

import config as configuration
import documents
from errors import HarnessError


def main(arguments=None):
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8", errors="replace")
    options = _parser().parse_args(arguments)
    try:
        root = configuration.require_root(os.getcwd())
        return options.run(root, options) or 0
    except HarnessError as error:
        if getattr(options, "json", False):
            print(json.dumps({"error": error.message, "fix": error.fix}, ensure_ascii=False))
        else:
            print(f"error: {error.message}", file=sys.stderr)
            if error.fix:
                print(f"fix: {error.fix}", file=sys.stderr)
        return 1


def _show(options, result, text, notes=()):
    """The result as JSON, or as text with the notes below it."""
    if options.json:
        print(json.dumps({**result, "notes": list(notes)} if notes else result, indent=2, ensure_ascii=False))
        return
    print(text)
    for note in notes:
        print(note)


def _text(value):
    """An option value; a single hyphen reads standard input."""
    return sys.stdin.buffer.read().decode("utf-8-sig").replace("\r\n", "\n") if value == "-" else value


# Reading commands

def _next(root, options):
    import briefing
    import remote
    step = briefing.next_step(root)
    title = f"{step['action']} {step['task']}: {step['title']}\n" if step["task"] else ""
    unpushed = remote.unpushed_note(root, configuration.load(root))
    _show(options, step, f"{title}why: {step['reason']}\nrun: {step['command']}",
          [f"note: {unpushed}"] if unpushed else [])


def _brief(root, options):
    import briefing
    print(briefing.brief(root, key=options.session))


def _context(root, options):
    import briefing
    found = briefing.reading_list(root, options.task)
    lines = ["Read first:", *(_reading_line(item) for item in found["first"])]
    if found["open"]:
        lines += ["", "Open issues of the domain, to know about:"]
        lines += [f"- {item['path']}: {item['title']} ({item['why']})" for item in found["open"]]
    lines += ["", "Open only when the pages lack an answer:"]
    lines += [f"- {item['path']}: {item['title']} ({item['why']})" for item in found["second"]] or ["- nothing"]
    lines += ["", "If neither has the answer, tell the owner. Do not invent one."]
    _show(options, found, "\n".join(lines))


def _reading_line(item):
    if not item["path"]:
        return f"- {item['note']} ({item['why']})"
    title = f": {item['title']}" if item["title"] else ""
    note = f": {item['note']}" if item.get("note") else ""
    return f"- {item['path']}{title} ({item['why']}){note}"


def _where(root, options):
    import knowledge
    found = knowledge.where(root, options.fact)
    lines = [found["advice"]]
    lines += [f"- {page['path']} ({page['match']:.0%}): {page['title']}. {page['summary']}" for page in found["pages"]]
    if found["discovery"]:
        lines += ["Discovery documents (ideas, not built yet):",
                  *(f"- {item['path']} ({item['match']:.0%}): {item['title']}. {item['summary']}" for item in found["discovery"])]
    _show(options, found, "\n".join(lines))


def _check(root, options):
    import validate
    from project import Project
    project = Project.load(root)
    found = validate.problems(project)
    if options.secrets:
        import secretscan
        found += [validate.Problem(finding.path, f"looks like a secret: {finding}", secretscan.FIX)
                  for finding in secretscan.in_commits(root, project.config, "HEAD")]
    errors = sum(problem.level == "error" for problem in found)
    if options.json:
        print(json.dumps([problem.entry() for problem in found], indent=2, ensure_ascii=False))
    else:
        for problem in found:
            print(problem)
        print(f"{errors} errors, {len(found) - errors} warnings")
    return 1 if errors else 0


def _render(root, options):
    import integrity
    import workspace
    changed = workspace.write_generated(root)
    if (root / "harness").is_dir() and integrity.recorded(root) is None:
        integrity.record(root)
        changed.append(integrity.CHECKSUMS)
    print("written: " + ", ".join(changed) if changed else "already current")


def _sync(root, options):
    import workspace
    text, notes = workspace.sync(root)
    print("\n".join([text, *notes]))


# Tasks

def _task_new(root, options):
    import tasks
    sections = tasks.make_sections(_text(options.body), options.goal, options.context, options.detail, options.step,
                                   options.accept)
    result, notes = tasks.new(root, options.title, options.domain, options.kind, sections, options.milestone,
                              options.depends_on, options.fixes, options.touches, options.source)
    _show(options, result, f"{result['id']} planned: {result['path']}", notes)


def _task_split(root, options):
    import tasks
    result, notes = tasks.split(root, options.id, options.title, options.goal, options.steps, options.acceptance,
                                options.accept, options.details)
    _show(options, result, f"{result['id']} planned, it waits for {options.id}: {result['path']}", notes)


def _task_claim(root, options):
    import tasks
    result, notes = tasks.claim(root, options.id, options.resume, options.force)
    lines = [f"{options.id} is yours: {result['path']}", *(f"warning: {text}" for text in result["warnings"])]
    if result["alternatives"]:
        lines.append(f"without overlap: {', '.join(result['alternatives'])}. Offer the owner to take one of them "
                     f"instead: python harness task release {options.id}")
    lines.append(f"now: python harness context {options.id}")
    _show(options, result, "\n".join(lines), notes)


def _task_progress(root, options):
    import tasks
    if not (options.text or options.step or options.accept):
        raise HarnessError("nothing to record", 'give --text "<state>", --step <number> or --accept <number>')
    result, notes = tasks.progress(root, options.id, _text(options.text), options.step, options.accept,
                                   options.title)
    _show(options, result, f"{result['id']}: recorded and committed on this branch", notes)


def _task_state(root, options):
    import tasks
    if options.action == "block":
        result, notes = tasks.block(root, options.id, options.reason)
    elif options.action == "unblock":
        result, notes = tasks.unblock(root, options.id)
    elif options.action == "release":
        result, notes = tasks.release(root, options.id, options.force)
    else:
        result, notes = tasks.cancel(root, options.id, options.reason, options.force)
    _show(options, result, f"{result['id']} is now in {result['path']}", notes)


def _task_complete(root, options):
    import completion
    report = (lambda text: None) if options.json else print
    result, notes = completion.complete(root, options.id, _text(options.result), options.no_knowledge,
                                        options.confirmed, report)
    main_branch = configuration.load(root)["main_branch"]
    _show(options, result, f"{result['id']} is complete and merged into {main_branch} as {result['commit']}. "
                           "This worktree is finished; from the main checkout: python harness cleanup --apply", notes)


# Issues, documents, sessions

def _issue_new(root, options):
    import issues
    result, notes = issues.new(root, options.title, options.domain, options.severity, _text(options.problem),
                               options.evidence, options.why_not_now, options.found_in)
    lines = [f"{result['id']} open: {result['path']}"]
    if result["similar"]:
        lines += ["similar open issues: " + ", ".join(result["similar"]),
                  f'if it is the same problem: python harness issue close {result["id"]} '
                  '--resolution "Duplicate of <ID>"']
    _show(options, result, "\n".join(lines), notes)


def _issue_close(root, options):
    import issues
    result, notes = issues.close(root, options.id, options.resolution)
    _show(options, result, f"{result['id']} closed: {result['path']}", notes)


def _kb_new(root, options):
    import knowledge
    result, notes = knowledge.new(root, options.page, options.title, options.summary, options.owns, options.source,
                                  _text(options.body), options.distinct)
    _show(options, result, f"created {result['path']}", notes)


def _kb_confirm(root, options):
    import completion
    result = completion.confirm_page(root, options.page, options.task)
    _show(options, result, f"confirmed {result['slug']} for the current state of: {', '.join(result['sources'])}")


def _discovery_new(root, options):
    import knowledge
    result, notes = knowledge.new_discovery(root, options.category, options.title, options.summary, options.domain)
    _show(options, result, f"created {result['path']}", notes)


def _category_add(root, options):
    import sessions
    result, notes = sessions.add_category(root, options.name, options.parent)
    _show(options, result, f"category added: {result['name']}", notes)


def _session_open(root, options):
    import sessions
    key, result, warnings, free = sessions.open_session(root, options.category, options.task, options.document,
                                                        options.topic, options.force, options.after)
    if options.start or options.foreground:
        import launch
        again = sessions.open_command(options.category, options.task, options.document, options.topic, options.after)
        result = launch.start(root, key, result, again, options.foreground)
        if options.foreground:
            text = f"ready: {result['title']}. The owner runs this line in a terminal:\n\n{result['command']}\n"
        else:
            text = f"started in the background: {result['title']}, in {result['folder']}\n{result['output']}".rstrip()
        _show(options, result, text)
    else:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    for warning in warnings:
        print(f"warning: {warning}", file=sys.stderr)
    if free:
        print(f"without overlap: {', '.join(free)}", file=sys.stderr)


def _session_handoff(root, options):
    import sessions
    result = sessions.handoff(root, options.session, options.document, options.note)
    if result["leads"]:
        text = (f"This session has no state to save; a new one goes on with the same job. End the turn now.\n\n"
                f"In the desktop app, where you have the tool start_session, end it with this message:\n\n{result['message']}"
                f"\n\nIn the terminal, give the owner this line to run, and say that this session can be closed:\n\n"
                f"{result['command']}")
    else:
        text = (f"The state is saved. In the desktop app, where you have the tool start_session, end the turn "
                f"with this message:\n\n{result['message']}\n\nIn the terminal, run this and end the turn "
                f"with the title it prints:\n\n{result['command']} --start")
    _show(options, result, text)


def _session_prompt(root, options):
    import sessions
    print(sessions.prompt_of(root, options.key))


def _session_list(root, options):
    import registry
    entries = sorted(registry.entries(root), key=lambda entry: entry["started"])
    if options.json:
        print(json.dumps(entries, indent=2, ensure_ascii=False))
        return
    for entry in entries:
        share = f", context {entry['context_share']:.0%}" if entry["context_share"] else ""
        print(f"{entry['key']}: {entry['title']}, {entry['state']}, last seen {entry['last_seen'][:16]}{share}")
    if not entries:
        print("no sessions yet")


# Service commands

def _install_git_hook(root, options):
    import github
    written = github.install_hooks(root)
    print("\n".join(f"installed {path}" for path in written) or "installed already")


def _git_hook(root, options):
    """Called by git. A refusal goes to standard error, which git shows."""
    import github
    import secretscan
    config = configuration.load(root)
    options.json = options.secrets = False
    if options.event == "pre-push":
        updates = sys.stdin.buffer.read().decode("utf-8", "replace")
        reasons, checks = github.before_push(root, updates, *options.remote[:1])
        _refuse_git(reasons)
        refused = max(1 if reasons else 0, _check(root, options) if checks else 0)
        return refused or github.upload_large_files(root, updates, options.remote)
    import validate
    secrets = secretscan.staged(root, config)
    _refuse_git([*(f"looks like a secret: {finding}" for finding in secrets), *([secretscan.FIX] if secrets else [])])
    refused, warnings, others = validate.of_commit(root)
    for problem in refused + warnings:
        print(problem, file=sys.stderr)
    if others:
        print(f"note: {len(others)} errors in files that this commit does not contain:\n"
              + "\n".join(f"  {problem}" for problem in others), file=sys.stderr)
    return 1 if secrets or refused else 0


def _refuse_git(reasons):
    for reason in reasons:
        print(f"harness: {reason}", file=sys.stderr)


def _github_status(root, options):
    import github
    found = github.status(root)
    if found["remote"] is None:
        lines = ["no remote: python harness github connect <url>"]
    else:
        answer = "reachable" if found["reachable"] else f"does not answer ({found['failure']})"
        lines = [f"remote: {found['remote']}, {answer}",
                 f"main: {found['ahead']} unpushed commits, {found['behind']} new ones on the remote"]
        lines += [] if found["push"] else ["push is off in harness.json: nothing is fetched or pushed on its own"]
        lines += [f"last workflow run on GitHub: {found['ci']}"] if found["ci"] else []
    lines.append("hooks: " + ", ".join(f"{name} {state}" for name, state in found["hooks"].items())
                 + ("" if set(found["hooks"].values()) == {"installed"} else "; run: python harness install-git-hook"))
    if found["leftovers"]:
        lines.append(f"{found['leftovers']} finished branches or worktrees: python harness cleanup")
    _show(options, found, "\n".join(lines))


def _github_connect(root, options):
    import github
    notes = github.connect(root, options.url)
    _show(options, {"remote": options.url}, f"connected to {options.url}. The whole history of main is there now, and "
                                            "every state change is pushed from here on.", notes)


def _cleanup(root, options):
    import cleanup
    found = cleanup.apply(root) if options.apply else cleanup.survey(root)
    lines = [f"{'removed' if options.apply else 'finished'}: {_leftover(item)}" for item in found["remove"]]
    lines += [f"kept: {_leftover(item)}: {item['reason']}" for item in found["keep"]]
    if found["remove"] and not options.apply:
        lines.append("remove the finished ones: python harness cleanup --apply")
    _show(options, found, "\n".join(lines) or "nothing to clean up")


def _leftover(item):
    return " in ".join(filter(None, (item["branch"] or "detached commit", item["worktree"])))


def _serve(root, options):
    import dashboard
    import projects
    projects.register(root)
    return dashboard.serve(root, port=options.port, browser=not options.no_browser)


def _upgrade(root, options):
    import integrity
    changed = integrity.upgrade(root, options.source, options.force)
    print("replaced: " + ", ".join(changed) + "\nreview and commit harness/" if changed else "already current")


def _parser():
    parser = argparse.ArgumentParser(prog="python harness",
                                     description="Owns the state of tasks, issues and documents.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="command")

    def add(group, name, run, summary, *arguments, as_json=True):
        command = group.add_parser(name, help=summary, description=summary)
        command.set_defaults(run=run, action=name)
        for names, settings in arguments:
            command.add_argument(*names, **settings)
        if as_json:
            command.add_argument("--json", action="store_true", help="print the result as JSON")

    def argument(*names, **settings):
        return names, settings

    def family(name, summary):
        return commands.add_parser(name, help=summary, description=summary).add_subparsers(
            dest="action", required=True, metavar="action")

    many = {"action": "append", "default": []}
    task_id = argument("id", help="such as T-0012")
    force = argument("--force", action="store_true", help="do it although another session may be at work")
    session = argument("--session", help="session key, such as task-0018-2; found on its own inside Claude Code")

    add(commands, "next", _next, "say what to continue or start")
    add(commands, "brief", _brief, "what a new session sees first", session, as_json=False)
    add(commands, "context", _context, "the reading list of a task", argument("task"))
    add(commands, "where", _where, "find the page that owns a fact", argument("fact"))
    add(commands, "check", _check, "validate the whole project",
        argument("--secrets", action="store_true", 
                 help="also search every commit of this branch for keys, tokens, passwords and .env files"))
    add(commands, "sync", _sync, "exchange main with the remote and merge it into this worktree", as_json=False)
    add(commands, "render", _render, f"generate {documents.MASTER} and {documents.CONTENTS}", as_json=False)

    task = family("task", "move a task through its life")
    add(task, "new", _task_new, "file a planned task on the main branch",
        argument("--title", required=True),
        argument("--domain", required=True, help="the main one; `touches` may lie in others"),
        argument("--kind", required=True, choices=documents.TASK_KINDS),
        argument("--goal"),
        argument("--context", help="what to read, repeatable: [[domain/page]], [[discovery/<category>/<name>]] or `path`, "
                                   "then the part that matters", **many),
        argument("--detail", help="a number, rule, state or edge case of this task alone, repeatable", **many),
        argument("--step", help="repeatable", **many),
        argument("--accept", help="checkable statement, repeatable", **many),
        argument("--body", help="Markdown text of the sections instead of the options above; - reads stdin"),
        argument("--milestone", default=""), argument("--depends-on", help="task ID, repeatable", **many),
        argument("--fixes", help="issue ID, repeatable", **many),
        argument("--touches", help="path pattern such as src/auth/**, repeatable", **many),
        argument("--from", dest="source", help="discovery document the task was cut from; it is added to Context"))
    add(task, "split", _task_split, "move steps into a new task that waits for this one", task_id,
        argument("--title", required=True), argument("--goal", required=True),
        argument("--steps", required=True, type=_numbers, help="numbers of the steps to move: 5,6,7"),
        argument("--acceptance", type=_numbers, default=[], help="numbers of the statements to move"),
        argument("--details", type=_numbers, default=[],
                 help="numbers of the entries of Details to move; an entry is a list item, a paragraph or a table"),
        argument("--accept", help="new statement for the new task, repeatable", **many))
    add(task, "claim", _task_claim, "take a task on this branch", task_id,
        argument("--resume", action="store_true", help="continue a task of an earlier session"), force)
    add(task, "progress", _task_progress, "overwrite Progress, tick entries, commit", argument("id", nargs="?"),
        argument("--text", help="done, state of the work, next action, open questions; - reads stdin"),
        argument("--title", help="what was done, in up to 60 characters: it names the commit"),
        argument("--step", type=int, help="number of a finished step, repeatable", **many),
        argument("--accept", type=int, help="number of a met acceptance statement, repeatable", **many))
    add(task, "block", _task_state, "stop a task until something outside changes", task_id,
        argument("--reason", required=True))
    add(task, "unblock", _task_state, "the reason is gone", task_id)
    add(task, "release", _task_state, "give a claimed task back to the plan", task_id, force)
    add(task, "cancel", _task_state, "the task will not be done", task_id, argument("--reason", required=True), force)
    add(task, "complete", _task_complete, "run every check, then merge into the main branch",
        argument("id", nargs="?"), argument("--result", help="what changed; - reads stdin"),
        argument("--no-knowledge", help="why there is nothing to record"),
        argument("--confirmed", help="document that mentions the task and is still true, repeatable", **many))

    issue = family("issue", "problems the current task cannot fix")
    add(issue, "new", _issue_new, "report an issue on the main branch",
        argument("--title", required=True), argument("--domain", required=True),
        argument("--severity", required=True, choices=documents.SEVERITIES),
        argument("--problem", required=True), argument("--evidence", required=True),
        argument("--why-not-now", required=True, help="why the current task cannot fix it"),
        argument("--found-in", default="", help="task ID or place"))
    add(issue, "close", _issue_close, "close an issue without a task", argument("id", help="such as I-0003"),
        argument("--resolution", required=True))

    kb = family("kb", "knowledge pages")
    add(kb, "new", _kb_new, "create a page for a topic that has none", argument("page", help="<domain>/<page>"),
        argument("--title", required=True), argument("--summary", required=True),
        argument("--owns", required=True, help="term the page is the authority on, repeatable", action="append"),
        argument("--source", help="path pattern of the code it describes, repeatable", **many),
        argument("--body", help="Markdown text of the sections; - reads stdin"),
        argument("--distinct", help="why this is another topic than the similar page"))
    add(kb, "confirm", _kb_confirm, "a page is still true after the changes of a task", argument("page"),
        argument("--task", required=True))

    discovery = family("discovery", "documents of all categories but Tasks")
    add(discovery, "new", _discovery_new, "create a document", argument("--category", required=True),
        argument("--title", required=True), argument("--summary", required=True), argument("--domain", default=""))
    category = family("category", "groups of sessions")
    add(category, "add", _category_add, "add a category; every category works like Discovery, only Tasks is different",
        argument("name"), argument("--parent"))

    sessions = family("session", "categories and their numbered sessions")
    add(sessions, "open", _session_open, "reserve a number and print the arguments for start_session of the desktop app",
        argument("--category", required=True), argument("--task", help="default: the next one that can start"),
        argument("--document", help="discovery document to continue"), argument("--topic", help="what it is about"),
        argument("--after", metavar="KEY", help="go on from the note that this session left with handoff --note"),
        argument("--start", action="store_true", help="in the terminal: start it as a background session of claude"),
        argument("--foreground", action="store_true", help="like --start, but only print the line that starts it"), force)
    add(sessions, "prompt", _session_prompt, "what an opened session has to do",
        argument("key", help="such as task-0018"), as_json=False)
    add(sessions, "handoff", _session_handoff, "check that the state is saved and end the session", session,
        argument("--document", help="discovery document that holds the state"),
        argument("--note", help="the state in a few sentences, when the session wrote no document"))
    add(sessions, "list", _session_list, "all sessions with their keys")

    commands.add_parser("hook", help="answer a Claude Code hook event from stdin").add_argument("event")
    add(commands, "install-git-hook", _install_git_hook, "check every commit and push", as_json=False)
    git_hook = commands.add_parser("git-hook", help="called by the git hooks")
    git_hook.add_argument("event", choices=("pre-commit", "pre-push"))
    git_hook.add_argument("remote", nargs="*")
    git_hook.set_defaults(run=_git_hook)
    hosting = family("github", "the remote repository")
    add(hosting, "status", _github_status, "remote, unpushed commits, hooks, leftovers, last workflow run")
    add(hosting, "connect", _github_connect, "push to an empty repository and keep pushing", argument("url"))
    add(commands, "cleanup", _cleanup, "list merged branches and worktrees nobody uses",
        argument("--apply", action="store_true", help="remove them"))
    add(commands, "serve", _serve, "open the dashboard of all projects at this one", argument("--port", type=int),
        argument("--no-browser", action="store_true", help="only print the address"), as_json=False)
    add(commands, "upgrade", _upgrade, "replace harness/ with the version of the skeleton",
        argument("--from", dest="source", required=True, help="folder of the skeleton repository"),
        argument("--force", action="store_true", help="overwrite harness files edited here"), as_json=False)
    return parser


def _numbers(text):
    return [int(number) for number in text.split(",")]
