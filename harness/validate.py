"""All checks of a project. Each returns problems with a path, so that a hook can show those of one file."""

import re
from dataclasses import dataclass

import config as configuration
import documents
import gitrepo
import integrity
import patterns
import references
import render
import similarity
import skillcheck
from documents import checkboxes, count_lines, list_items
from project import Change, Project

TWICE = " exists twice"
FILE_ID = re.compile(r"([TI]-\d{4,})(-.*)?\.md")


@dataclass(frozen=True)
class Problem:
    path: str
    message: str
    fix: str = ""
    level: str = "error"

    def entry(self):
        return {"level": self.level, "path": self.path, "message": self.text()}

    def text(self):
        return f"{self.message}. Fix: {self.fix}" if self.fix else self.message

    def __str__(self):
        return f"{self.level}: {self.path}: {self.text()}"


def problems(project):
    found = [*_configuration(project), *_places(project)]
    found += [Problem(path, message, "write the header as `key: value` lines between two --- lines")
              for path, message in project.broken.items()]
    for document in project.documents.values():
        found += _headers(project, document)
        found += {"task": _task, "issue": _issue, "knowledge": _page, "discovery": _discovery}[document.kind](
            project, document)
        if document.kind in documents.SECTIONS:
            found += _sections(document)
    found += _identifiers(project)
    found += _dependencies(project)
    found += _owners(project)
    found += _links(project)
    found += _reading(project)
    found += _copies(project)
    found += _markers(project)
    found += _skills(project)
    found += _generated(project)
    found += _harness_files(project)
    found += _git_hooks(project)
    return found


def errors(project):
    return [problem for problem in problems(project) if problem.level == "error"]


def of_commit(root):
    """(errors that refuse the commit in progress, warnings about its files, errors elsewhere).

    A commit answers for its own files, for errors it causes elsewhere, for the generated files and for IDs given twice,
    but not for what another session is still writing.
    """
    import secretscan
    project = Project.load(root)
    index = secretscan.commit_index(root)
    listed = gitrepo.run(root, "diff", "--cached", "--name-only", "-z", "--no-renames", index=index).stdout
    paths = [path for path in listed.split("\0") if path]
    before = {_key(problem) for problem in errors(project.with_change(_state(root, paths, "HEAD:")))}
    refused, warnings, others = [], [], []
    for problem in problems(project.with_change(_state(root, paths, ":", index))):
        own = problem.path in paths or problem.path in documents.GENERATED or TWICE in problem.message
        if problem.level == "error" and (own or _key(problem) not in before):
            refused.append(problem)
        elif own:
            warnings.append(problem)
        elif problem.level == "error":
            others.append(problem)
    return refused, warnings, others


def _key(problem):
    return problem.path, problem.message


def _state(root, paths, source, index=None):
    """The change that gives these files the state they have in HEAD or in the index.

    Only documents and harness.json get their text. Of all others a check needs the name, and a git call for each file
    of a large commit takes minutes.
    """
    listing = ("ls-tree", "-r", "-z", "--name-only", "HEAD") if source == "HEAD:" else ("ls-files", "-z", "--cached")
    there = set(gitrepo.run(root, *listing, check=False, index=index).stdout.split("\0"))  # no HEAD: the first commit
    change = Change()
    for path in paths:
        if path not in there:
            change.deletes.add(path)
        elif path.endswith(".md") or path == configuration.FILE_NAME:
            change.writes[path] = gitrepo.run(root, "show", source + path, index=index).stdout
        else:
            change.writes[path] = ""
    return change


def _configuration(project):
    path = configuration.FILE_NAME
    config = project.config
    unknown = [key for key in config if key not in configuration.DEFAULTS]
    unknown += [f"limits.{key}" for key in config["limits"] if key not in configuration.DEFAULTS["limits"]]
    yield from (Problem(path, f'unknown key "{key}"', "correct the name or remove it") for key in unknown)
    names = [category["name"] for category in config["categories"]]
    for category in config["categories"]:
        if names.count(category["name"]) > 1:
            yield Problem(path, f'category "{category["name"]}" is listed twice', "remove one")
        if category["parent"] and category["parent"] not in names:
            yield Problem(path, f'category "{category["name"]}" has an unknown parent "{category["parent"]}"',
                          "name an existing category")


def _places(project):
    """Markdown files that are neither documents of the harness nor in an allowed place."""
    allowed = [*project.config["markdown_allowed"], *documents.GENERATED, "harness/**"]
    for path in sorted(project.texts):
        if documents.kind_of(path) or patterns.matches_any(path, allowed):
            continue
        if path.startswith(f"{documents.FOLDER}/"):
            yield Problem(path, f"this is not a place for a document in {documents.FOLDER}/",
                          "move its content into a document made with the harness and delete it")
        else:
            yield Problem(path, "stray Markdown file",
                          'move the content where `python harness where "<fact>"` says and delete the file; '
                          "if the file is meant to be here, add it to markdown_allowed in harness.json")


def _headers(project, document):
    kind = document.kind
    for key in documents.REQUIRED_HEADERS[kind]:
        if not document.get(key):
            yield Problem(document.path, f"the header lacks `{key}`", f"add `{key}:` to the header")
    for key in document.headers:
        if key not in documents.HEADERS[kind]:
            yield Problem(document.path, f"unknown header `{key}`",
                          f"a {kind} document has: {', '.join(documents.HEADERS[kind])}")
    domain = document.get("domain")
    if domain and domain not in project.config["domains"]:
        yield Problem(document.path, f'domain "{domain}" is not registered',
                      f"use one of: {', '.join(project.config['domains']) or 'none yet'}; "
                      "or add it to domains in harness.json")
    limit = project.config["limits"][{"task": "task_lines", "issue": "issue_lines", "knowledge": "knowledge_lines",
                                      "discovery": "discovery_lines"}[kind]]
    lines = len(project.texts[document.path].rstrip("\n").split("\n"))
    if lines > limit:
        yield Problem(document.path, f"{lines} lines, the limit is {limit}",
                      {"task": "shorten it or run python harness task split",
                       "knowledge": "shorten it or move a topic of its own to a new page"}.get(kind, "shorten it"))


def _choice(document, key, allowed):
    value = document.get(key)
    if value and value not in allowed:
        yield Problem(document.path, f'`{key}: {value}` is not allowed', f"use one of: {', '.join(allowed)}")


def _sections(document):
    allowed = documents.SECTIONS[document.kind]
    names = [name for name, _ in document.sections]
    if document.preamble:
        yield Problem(document.path, "text between the header and the first section", "move it into a section")
    for name in dict.fromkeys(names):
        if name not in allowed:
            yield Problem(document.path, f'unknown section "{name}"', f"allowed: {', '.join(allowed)}")
        elif names.count(name) > 1:
            yield Problem(document.path, f'section "{name}" appears twice', "join the two")
    for name in _required_sections(document):
        if not document.section(name):
            state = "is empty" if name in names else "is missing"
            yield Problem(document.path, f'section "{name}" {state}', f"fill in `## {name}`")
    optional = documents.OPTIONAL_SECTIONS.get(document.kind, ())
    for name in optional:
        if name in names and not document.section(name):
            yield Problem(document.path, f'section "{name}" is empty', "fill it in or remove it")
    for name in allowed:
        if name in names and name not in (*_required_sections(document), *optional):
            yield Problem(document.path, f'a document in {document.folder}/ has no section "{name}"', "remove it")


def _required_sections(document):
    if document.kind == "task":
        required = ["Goal", "Context", "Steps", "Acceptance"]
        required += ["Progress"] if document.folder in ("in-progress", "blocked") else []
        return required + (["Result"] if document.folder == "completed" else [])
    if document.kind == "issue":
        return documents.SECTIONS["issue"][:3 if document.folder == "open" else 4]
    return documents.SECTIONS[document.kind]


def _task(project, task):
    limits = project.config["limits"]
    yield from _choice(task, "kind", documents.TASK_KINDS)
    counts = (
        ("Goal", count_lines(task.section("Goal")), limits["goal_lines"], "lines"),
        ("Context", len(list_items(task.section("Context"))), limits["context_links"], "links"),
        ("Details", count_lines(task.section("Details")), limits["details_lines"], "lines"),
        ("Steps", len(checkboxes(task.section("Steps"))), limits["steps"], "steps"),
        ("Acceptance", len(checkboxes(task.section("Acceptance"))), limits["acceptance"], "statements"),
        ("Progress", count_lines(task.section("Progress")), limits["progress_lines"], "lines"),
        ("Result", count_lines(task.section("Result")), limits["result_lines"], "lines"),
    )
    for name, count, limit, unit in counts:
        if count > limit:
            fix = {"Steps": f"python harness task split {task.get('id')}",
                   "Details": "move what several tasks need to the discovery document, or split the task"}.get(
                       name, "shorten it")
            yield Problem(task.path, f'"{name}" has {count} {unit}, the limit is {limit}', fix)
    for name in ("Steps", "Acceptance"):
        text = task.section(name)
        if text and not checkboxes(text):
            yield Problem(task.path, f'"{name}" has no checkboxes', "write each entry as `- [ ] text`")
        elif text and any(line.startswith(("- ", "* ")) and not documents.CHECKBOX.match(line)
                          for line in text.split("\n")):
            yield Problem(task.path, f'"{name}" has entries without a checkbox', "write each entry as `- [ ] text`")
        elif task.folder == "completed" and not all(ticked for ticked, _ in checkboxes(text)):
            yield Problem(task.path, f'a completed task has open entries in "{name}"', "tick or remove them")
    needed = {"completed": ("branch", "started", "finished"), "canceled": ("reason",)}.get(task.folder, ())
    lacks = [f"`{key}`" for key in needed if not task.get(key)]
    if lacks:
        yield Problem(task.path, f"a {task.folder} task lacks {', '.join(lacks)}, so the harness did not move it here",
                      f"move the file back to {documents.place('tasks', 'planned')}/ and run python harness task "
                      + ("claim, then task complete" if task.folder == "completed" else "cancel"))
    if task.folder == "in-progress" and not task.get("branch"):
        yield Problem(task.path, "a task in progress has no branch",
                      f"move the file back to {documents.place('tasks', 'planned')}/ and run python harness task claim")


def _issue(project, issue):
    yield from _choice(issue, "severity", documents.SEVERITIES)
    found_in = issue.get("found_in")
    if documents.TASK_ID.fullmatch(found_in) and project.find(found_in) is None:
        yield Problem(issue.path, f"found_in names {found_in}, which does not exist", "correct the ID")


def _page(project, page):
    if page.get("domain") and page.get("domain") != page.folder:
        yield Problem(page.path, f'the page is in the folder {page.folder}/ but its domain is "{page.get("domain")}"',
                      "make the two agree")
    for pattern in page.get("sources"):
        if not any(patterns.matches(path, pattern) for path in project.files):
            yield Problem(page.path, f"source {pattern} matches no file",
                          "name the file that holds this now, and check that the page is still true")


def _discovery(project, document):
    yield from _choice(document, "status", documents.DISCOVERY_STATUSES)
    if project.category_of(document) is None:
        yield Problem(document.path, f'no category other than Tasks has the folder "{document.folder}"',
                      "move the document to the folder of a category, or run python harness category add")


def _identifiers(project):
    seen = {}
    for document in project.of_kind("task") + project.of_kind("issue"):
        name = FILE_ID.fullmatch(document.path.rsplit("/", 1)[1])
        identifier = document.get("id")
        if not name or name.group(1) != identifier:
            yield Problem(document.path, f"the file name does not start with the id {identifier}",
                          "restore the name the harness gave it")
        if identifier in seen:
            yield Problem(document.path, f"{identifier}{TWICE}, also in {seen[identifier]}",
                          "delete the outdated copy")
        seen.setdefault(identifier, document.path)


def _dependencies(project):
    waits_for = {task.get("id"): task.get("depends_on") for task in project.of_kind("task")}
    for task in project.of_kind("task"):
        for needed in task.get("depends_on"):
            found = project.find(needed)
            if found is None or found.kind != "task":
                yield Problem(task.path, f"depends_on names {needed}, which is not a task", "correct the ID")
            elif found.folder == "canceled" and task.folder in ("planned", "blocked"):
                yield Problem(task.path, f"depends on {needed}, which is canceled", "remove it from depends_on")
        for fixed in task.get("fixes"):
            found = project.find(fixed)
            if found is None or found.kind != "issue":
                yield Problem(task.path, f"fixes names {fixed}, which is not an issue", "correct the ID")
        if _reaches(waits_for, task.get("id")):
            yield Problem(task.path, "depends on itself through depends_on", "break the circle")


def _reaches(waits_for, start):
    queue, seen = list(waits_for[start]), set()
    while queue:
        current = queue.pop()
        if current == start:
            return True
        if current not in seen:
            seen.add(current)
            queue += waits_for.get(current, [])
    return False


def _owners(project):
    owners = {}
    for page in project.of_kind("knowledge"):
        for term in dict.fromkeys(term.casefold().strip() for term in page.get("owns")):
            if term in owners:
                yield Problem(page.path, f'"{term}" is already owned by [[{owners[term]}]]',
                              f"keep the explanation there, link to it here and remove the term from `owns`")
            owners.setdefault(term, page.slug)


def _links(project):
    for document in project.live():
        for target in references.targets(document.body()):
            path = references.path_of(target)
            if path not in project.documents:
                yield Problem(document.path, f"[[{target}]] leads to no document, {path} does not exist",
                              f"link an existing page from {documents.CONTENTS}, or a discovery document as "
                              "[[discovery/<category>/<name>]]")


def _reading(project):
    """The files that Context names exist, or a task that this one waits for creates them."""
    for task in project.of_kind("task", *documents.UNFINISHED):
        started = task.folder != "planned"
        linked = {references.path_of(target) for target in references.targets(task.section("Context") or "")}
        for path in dict.fromkeys(reading.path for reading in references.context(task)):
            if not path or path in linked or references.exists(project, path):
                continue
            if started and patterns.matches_any(path, task.get("touches")):
                continue  # the task has moved or deleted it itself
            creators = [other.get("id") for other in references.creators(project, task, path)]
            if not creators:
                yield Problem(task.path, f"Context names {path}, which does not exist",
                              "correct the path. If another task creates the file, cover it by `touches` of that task; "
                              "what is no path stands without backticks at the start of its entry")
                continue
            if not _waits_for(project, task) & set(creators):  # else it will be there in time
                yield Problem(task.path, f"Context names {path}, which does not exist yet; {' or '.join(creators)} "
                              "covers it by `touches`", f"add {creators[0]} to depends_on, or this task may start without "
                              "the file", "warning")


def _waits_for(project, task):
    """The IDs of all tasks that have to be completed before this one, also through others."""
    found, queue = set(), list(task.get("depends_on"))
    while queue:
        needed = project.find(queue.pop())
        if needed and needed.get("id") not in found:
            found.add(needed.get("id"))
            queue += needed.get("depends_on")
    return found


def _copies(project):
    """Allowed files such as skills may repeat each other; repeating a document of the harness is an error.

    A discovery document that was cut into tasks stays whole until the last one is completed, so the pages of the first
    ones may say the same.
    """
    live = {document.path for document in project.live()}
    texts = {path: _own_words(text) for path, text in project.texts.items()
             if path in live or not (documents.kind_of(path) or path in documents.GENERATED
                                     or path.startswith("harness/"))}
    for path, line, other, other_line in similarity.copied(texts, project.config["limits"]["copied_words"]):
        pair = [project.documents.get(name) for name in (path, other)]
        if {document.kind for document in pair if document} == {"knowledge", "discovery"} and any(
                document.kind == "discovery" and document.get("tasks") for document in pair):
            continue
        if path in live or other in live:
            yield Problem(path if path in live else other,
                          f"the paragraph at {path}:{line} repeats {other}:{other_line}",
                          "keep it in the document that owns the topic and link to that one")


def _own_words(text):
    """The text with the header and the Context section blanked: two tasks may name the same reading.

    Line numbers stay the same.
    """
    lines = text.split("\n")
    closing = lines.index("---", 1) if lines[0] == "---" and "---" in lines[1:] else -1
    result = []
    inside_context = False
    for number, line in enumerate(lines):
        if line.startswith("## "):
            inside_context = line[3:].strip() == "Context"
        result.append("" if number <= closing or inside_context else line)
    return "\n".join(result)


def _markers(project):
    for path, text in project.texts.items():
        if path.startswith("harness/"):
            continue
        for number, line in enumerate(documents.prose(text).split("\n"), 1):
            if "ADAPT:" in line:
                yield Problem(path, f"line {number}: an ADAPT: marker is left",
                              "rewrite the place for this project and remove the marker")


def _skills(project):
    for folder in sorted((project.root / ".claude" / "skills").glob("[!._]*/")):
        for finding in skillcheck.check(folder) if any(folder.iterdir()) else ():
            yield Problem(f".claude/skills/{folder.name}/{finding.file}", finding.message,
                          level="error" if finding.broken else "warning")


def _generated(project):
    for path, text in render.generated(project).items():
        if project.texts.get(path) != text:
            yield Problem(path, "does not match the documents", "python harness render")


def _git_hooks(project):
    import github
    missing = github.missing_hooks(project.root)
    if missing:
        yield Problem(".git/hooks", f"{' and '.join(missing)} missing, so commits and pushes are not checked", github.INSTALL,
                      "warning")


def _harness_files(project):
    for path in integrity.edited(project.root):
        yield Problem(path, "a harness file was edited in this project",
                      "make the change in the skeleton, then python harness upgrade --from <folder>")
    if (project.root / "harness").is_dir() and integrity.recorded(project.root) is None:
        yield Problem(integrity.CHECKSUMS, "no checksums, so edited harness files go unnoticed",
                      "python harness render", "warning")
