"""The document types: their folders, headers and sections, and how a file is read and written."""

import re
from dataclasses import dataclass, field

import headers

TASK_ID = re.compile(r"T-\d{4,}")
ISSUE_ID = re.compile(r"I-\d{4,}")
ANY_ID = re.compile(r"\b[TI]-\d{4,}\b")
TASK_FOLDERS = ("planned", "in-progress", "blocked", "completed", "canceled")
UNFINISHED = ("planned", "in-progress", "blocked")
ISSUE_FOLDERS = ("open", "closed")
TASK_KINDS = ("feature", "fix", "chore", "exploration")
SEVERITIES = ("blocking", "severe", "minor", "backlog")
DISCOVERY_STATUSES = ("draft", "refined", "absorbed")
FOLDER = "project"  # holds all documents of the harness; every path below is made from it
MASTER = f"{FOLDER}/MASTER.md"
CONTENTS = f"{FOLDER}/knowledge/CONTENTS.md"
GENERATED = (MASTER, CONTENTS)
EXAMPLE = f"{FOLDER}/discovery/ideas/sound.md"  # for messages that ask for a path
NO_PROGRESS = "Nothing done yet."

LISTS = {"depends_on", "fixes", "touches", "owns", "sources", "tasks"}
HEADERS = {
    "task": ("id", "title", "domain", "kind", "milestone", "depends_on", "fixes", "touches", "branch", "created",
             "started", "finished", "reason"),
    "issue": ("id", "title", "domain", "severity", "found_in", "created", "closed"),
    "knowledge": ("title", "summary", "domain", "owns", "sources", "tasks", "distinct"),
    "discovery": ("title", "summary", "status", "domain", "tasks"),
}
REQUIRED_HEADERS = {
    "task": ("id", "title", "domain", "kind", "created"),
    "issue": ("id", "title", "domain", "severity", "created"),
    "knowledge": ("title", "summary", "domain", "owns"),
    "discovery": ("title", "summary", "status"),
}
SECTIONS = {
    "task": ("Goal", "Context", "Details", "Steps", "Acceptance", "Progress", "Result"),
    "issue": ("Problem", "Evidence", "Why not fixed now", "Resolution"),
    "knowledge": ("What it is", "How it works", "Reuse", "Decisions"),
}
OPTIONAL_SECTIONS = {"task": ("Details",)}
CHECKBOX = re.compile(r"- \[([ xX])\] (.*)")
LIST_ITEM = re.compile(r"(?:[-*]|\d+[.)]) ")
CODE_FENCE = re.compile(r"\s*(```|~~~)")


@dataclass
class Document:
    kind: str
    path: str
    headers: dict = field(default_factory=dict)
    sections: list = field(default_factory=list)  # [title, text] pairs, in file order
    preamble: str = ""

    def get(self, key):
        return self.headers.get(key, [] if key in LISTS else "")

    def section(self, title):
        for name, text in self.sections:
            if name == title:
                return text
        return None

    def set_section(self, title, text):
        for pair in self.sections:
            if pair[0] == title:
                pair[1] = text.strip()
                return
        self.sections.append([title, text.strip()])

    def remove_section(self, title):
        self.sections = [pair for pair in self.sections if pair[0] != title]

    @property
    def folder(self):
        """For a task or issue: its status."""
        return self.path.split("/")[2]

    @property
    def slug(self):
        """For a page or discovery document: its path without the two upper folders and .md."""
        return self.path.split("/", 2)[2].removesuffix(".md")

    def body(self):
        parts = [self.preamble.strip()] if self.preamble.strip() else []
        parts += [f"## {title}\n\n{text}".rstrip() for title, text in self.sections]
        return "\n\n".join(parts)

    def text(self):
        order = HEADERS[self.kind]
        known = {key: self.headers[key] for key in order if self.headers.get(key) not in (None, "", [])}
        unknown = {key: value for key, value in self.headers.items() if key not in order}
        return f"---\n{headers.dump({**known, **unknown})}\n---\n\n{self.body()}\n"


def place(*names):
    """The path of a file or folder below the folder of the documents."""
    return "/".join((FOLDER, *names))


def kind_of(path):
    """The document type a path belongs to, or None."""
    parts = path.split("/")
    if not path.endswith(".md") or path in GENERATED or len(parts) != 4 or parts[0] != FOLDER:
        return None
    if parts[1] == "tasks" and parts[2] in TASK_FOLDERS:
        return "task"
    if parts[1] == "issues" and parts[2] in ISSUE_FOLDERS:
        return "issue"
    return parts[1] if parts[1] in ("knowledge", "discovery") else None


def parse(path, text):
    """Raises headers.HeaderError when the header cannot be read."""
    header, body = headers.split(text)
    if header is None:
        raise headers.HeaderError("the file has no header between --- lines")
    values = headers.parse(header)
    for key in LISTS & values.keys():
        if isinstance(values[key], str):
            values[key] = [values[key]] if values[key] else []
    for key, value in values.items():
        if key not in LISTS and isinstance(value, list):
            raise headers.HeaderError(f"`{key}` takes one value, not a list")
    preamble, sections = split_sections(body)
    return Document(kind_of(path), path, values, sections, preamble)


def split_sections(body):
    preamble = []
    sections = []
    fenced = False
    for line in body.split("\n"):
        if CODE_FENCE.match(line):
            fenced = not fenced
        if line.startswith("## ") and not fenced:
            sections.append([line[3:].strip(), []])
        else:
            (sections[-1][1] if sections else preamble).append(line)
    return "\n".join(preamble).strip(), [[title, "\n".join(lines).strip()] for title, lines in sections]


def prose(text):
    """The text with code blocks and inline code blanked; line numbers stay the same."""
    result = []
    fenced = False
    for line in text.split("\n"):
        if CODE_FENCE.match(line):
            fenced = not fenced
            result.append("")
        else:
            result.append("" if fenced else re.sub(r"`[^`]*`", "``", line))
    return "\n".join(result)


def checkboxes(text):
    """[(ticked, statement)] of the top-level checkboxes."""
    found = (CHECKBOX.match(line) for line in (text or "").split("\n"))
    return [(match.group(1) != " ", match.group(2)) for match in found if match]


def tick(text, numbers):
    """Tick the checkboxes with these numbers, counted from 1."""
    lines = text.split("\n")
    count = 0
    for index, line in enumerate(lines):
        if CHECKBOX.match(line):
            count += 1
            if count in numbers:
                lines[index] = "- [x] " + line[6:]
    return "\n".join(lines)


def list_items(text):
    return [line for line in (text or "").split("\n") if re.match(r"[-*] ", line)]


def blocks(text):
    """The entries of a free text: each list item with what belongs to it, each paragraph, each table."""
    found = []
    after_blank = True
    fenced = False
    for line in (text or "").split("\n"):
        starts = not fenced and (LIST_ITEM.match(line) or after_blank and line[:1].strip())
        if CODE_FENCE.match(line):
            fenced = not fenced
        if found and not starts:
            found[-1] += "\n" + line
        elif line.strip():
            found.append(line)
        after_blank = not line.strip()
    return found


def headline(text, limit=60):
    """The first statement of a text as a title for a commit: one line, no marks, cut at a word."""
    line = next((line.strip() for line in (text or "").split("\n") if line.strip()), "")
    line = re.sub(r"^(?:[-*+]|\d+[.)]|#+)\s+", "", line)
    line = re.sub(r"^done:\s+(?=\S)", "", re.sub(r"[`*]|\[\[|\]\]", "", line), flags=re.IGNORECASE)
    line = re.split(r"(?<=[.!?;])\s", line)[0].rstrip(".;: ")
    line = line[:1].upper() + line[1:]
    if len(line) <= limit:
        return line
    return line[:limit].rsplit(" ", 1)[0].rstrip(",.;:") + "\u2026"


def count_lines(text):
    return sum(1 for line in (text or "").split("\n") if line.strip())


def slugify(text):
    """Lowercase words joined with hyphens; letters of any alphabet stay."""
    return "-".join(re.findall(r"[^\W_]+", text.lower()))[:60].strip("-")
