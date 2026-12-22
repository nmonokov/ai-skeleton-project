"""A project as the harness sees it: the configuration, the documents and the names of all files."""

import copy
import os
from dataclasses import dataclass, field
from pathlib import Path

import config as configuration
import documents
import gitrepo
import headers
from errors import HarnessError

SKIPPED_FOLDERS = {"node_modules", "__pycache__"}


@dataclass
class Change:
    """What a command wants to write. Nothing touches the disk until the whole change is validated."""

    writes: dict = field(default_factory=dict)  # path: text
    deletes: set = field(default_factory=set)

    def put(self, document, old_path=None):
        if old_path and old_path != document.path:
            self.writes.pop(old_path, None)
            self.deletes.add(old_path)
        self.writes[document.path] = document.text()

    @property
    def paths(self):
        return sorted(set(self.writes) | self.deletes)


class Project:
    def __init__(self, root, config, files, texts):
        self.root = Path(root)
        self.config = config
        self.files = files  # paths of all files, for patterns and links
        self.texts = texts  # path: text of every Markdown file
        self.documents = {}
        self.broken = {}  # path: why its header cannot be read
        for path, text in sorted(texts.items()):
            if documents.kind_of(path):
                try:
                    self.documents[path] = documents.parse(path, text)
                except headers.HeaderError as error:
                    self.broken[path] = str(error)

    @classmethod
    def load(cls, root):
        root = Path(root)
        files = _files(root)
        texts = {}
        for path in sorted(files):
            if path.endswith(".md"):
                try:
                    texts[path] = (root / path).read_text(encoding="utf-8-sig", errors="replace")
                except OSError:  # deleted but still tracked
                    continue
        return cls(root, configuration.load(root), {path for path in files if path in texts or (root / path).exists()},
                   texts)

    def with_change(self, change):
        texts = {path: text for path, text in self.texts.items() if path not in change.deletes}
        texts.update({path: text for path, text in change.writes.items() if path.endswith(".md")})
        config = self.config
        if configuration.FILE_NAME in change.writes:
            config = configuration.parse(change.writes[configuration.FILE_NAME])
        return Project(self.root, config, (self.files - change.deletes) | set(change.writes), texts)

    def of_kind(self, kind, *folders):
        return [document for document in self.documents.values()
                if document.kind == kind and (not folders or document.folder in folders)]

    def find(self, identifier):
        """The task or issue with this ID, or None."""
        for document in self.documents.values():
            if document.kind in ("task", "issue") and document.get("id") == identifier:
                return document
        return None

    def task(self, identifier, *folders):
        """A copy of the task, ready to be changed. Refuses a task outside `folders`."""
        return self._require("task", identifier, folders)

    def issue(self, identifier, *folders):
        return self._require("issue", identifier, folders)

    def _require(self, kind, identifier, folders):
        found = self.find(identifier)
        if found is None or found.kind != kind:
            raise HarnessError(f"there is no {kind} {identifier}",
                               f"python harness next, or look in {documents.MASTER}")
        if folders and found.folder not in folders:
            raise HarnessError(f"{identifier} is {found.folder}; this command needs it {' or '.join(folders)}")
        return copy.deepcopy(found)

    def page(self, slug):
        found = self.documents.get(documents.place("knowledge", f"{slug}.md"))
        if found is None:
            raise HarnessError(f"there is no knowledge page {slug}", f'python harness where "{slug}"')
        return copy.deepcopy(found)

    def live(self):
        """Documents that must be true now. Finished tasks and absorbed discovery are history."""
        return [document for document in self.documents.values() if is_live(document)]

    def category_of(self, document):
        """The name of the discovery category whose folder holds the document, or None."""
        for category in self.config["categories"]:
            if category["kind"] == "discovery" and documents.slugify(category["name"]) == document.folder:
                return category["name"]
        return None

    def next_id(self, kind):
        letter, folder = {"task": ("T", documents.place("tasks/")), "issue": ("I", documents.place("issues/"))}[kind]
        # File names count too, so that a file with a broken header does not lose its number.
        names = [path.rsplit("/", 1)[1] for path in self.texts if path.startswith(folder)]
        numbers = [int(name[2:].split("-")[0].split(".")[0]) for name in names
                   if documents.ANY_ID.match(name) and name.startswith(letter)]
        return f"{letter}-{max(numbers, default=0) + 1:04d}"


def is_live(document):
    if document.kind == "task":
        return document.folder in ("planned", "in-progress", "blocked")
    if document.kind == "issue":
        return document.folder == "open"
    return document.kind == "knowledge" or document.get("status") != "absorbed"


def _files(root):
    if gitrepo.git_folder(root):
        return gitrepo.files(root)
    found = set()
    for folder, folders, names in os.walk(root):
        folders[:] = [name for name in folders if name not in SKIPPED_FOLDERS and not name.startswith(".")]
        found.update((Path(folder) / name).relative_to(root).as_posix() for name in names)
    return found


def snapshot(root):
    """Everything the dashboard shows, as plain JSON values."""
    import registry
    import validate

    project = Project.load(root)
    tasks = [_task_entry(task) for task in _with_running_state(project)]
    return {
        "name": project.config["name"],
        "root": str(project.root),
        "domains": project.config["domains"],
        "tasks": sorted(tasks, key=lambda entry: entry["id"]),
        "issues": sorted((_issue_entry(issue) for issue in project.of_kind("issue")), key=lambda entry: entry["id"]),
        "knowledge": [_page_entry(page) for page in project.of_kind("knowledge")],
        "discovery": [_discovery_entry(project, document) for document in project.of_kind("discovery")],
        "sessions": registry.public_sessions(root),
        "categories": project.config["categories"],
        "context": project.config["context"],
        "messages": registry.messages(root),
        "problems": [problem.entry() for problem in validate.problems(project)],
    }


def _with_running_state(project):
    """Tasks, with the text of a running one taken from its branch: ticks reach main only at the merge."""
    tasks = project.of_kind("task")
    if not gitrepo.git_folder(project.root) or not any(task.get("branch") for task in tasks):
        return tasks
    folders = {tree["branch"]: tree["path"] for tree in gitrepo.worktrees(project.root)}
    result = []
    for task in tasks:
        folder = folders.get(task.get("branch"))
        if task.folder in ("in-progress", "blocked") and folder and Path(folder) != project.root:
            try:
                text = (Path(folder) / task.path).read_text(encoding="utf-8-sig")
                task = documents.parse(task.path, text)
            except (OSError, UnicodeDecodeError, headers.HeaderError):
                pass
        result.append(task)
    return result


def _entry(document, *keys):
    return {**{key: document.get(key) for key in keys}, "path": document.path}


def _task_entry(task):
    boxes = documents.checkboxes(task.section("Steps"))
    return {
        **_entry(task, "id", "title", "domain", "kind", "milestone", "depends_on", "fixes", "touches", "branch",
                 "created", "started", "finished"),
        "status": task.folder,
        "steps_done": sum(ticked for ticked, _ in boxes),
        "steps_total": len(boxes),
    }


def _issue_entry(issue):
    return {**_entry(issue, "id", "title", "domain", "severity", "found_in", "created", "closed"),
            "status": issue.folder}


def _page_entry(page):
    return {**_entry(page, "title", "summary", "domain", "owns", "sources", "tasks"), "slug": page.slug}


def _discovery_entry(project, document):
    return {**_entry(document, "title", "summary", "status", "domain", "tasks"), "slug": document.slug,
            "category": project.category_of(document) or document.folder}
