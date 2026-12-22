"""What a document points to: [[links]] to pages and discovery documents, and the entries of a task's Context."""

import re
from dataclasses import dataclass

import documents
import patterns

LINK = re.compile(r"\[\[([^\[\]\n]+)\]\]")
NAMED = re.compile(r"(?:,? and |, )?(?:\[\[([^\[\]\n]+)\]\]|`([^`\n]+)`)")
LINES_OF_FILE = re.compile(r":\d+(?:-\d+)?$")
DISCOVERY = "discovery/"


@dataclass(frozen=True)
class Reading:
    """One entry of Context: `path` is a path or a pattern, or empty for a text that names neither."""

    path: str
    note: str = ""


def targets(text):
    """The targets of all links, without label and anchor. Links in code are examples and do not count."""
    return list(dict.fromkeys(_clean(link) for link in LINK.findall(documents.prose(text))))


def _clean(link):
    return link.split("|")[0].split("#")[0].strip()


def path_of(target):
    """account/mfa is a knowledge page, discovery/ideas/sound a document of the category Ideas."""
    if target.startswith(DISCOVERY) and target.count("/") == 2:
        return documents.place(f"{target}.md")
    return documents.place("knowledge", f"{target}.md")


def link_to(document):
    return f"[[{DISCOVERY if document.kind == 'discovery' else ''}{document.slug}]]"


def context(task):
    """[Reading] of the Context section. An entry starts with what to read; the words after it say which part."""
    found = []
    for entry in _entries(task.section("Context") or ""):
        paths, rest = [], entry
        while named := NAMED.match(rest):
            link, code = named.groups()
            paths.append(path_of(_clean(link)) if link else _file(code))
            rest = rest[named.end():]
        note = rest.strip().lstrip(":,;.").strip()
        found += [Reading(path, note) for path in paths] or [Reading("", note)]
    return found


def _entries(text):
    """The list items, each joined with its continuation lines."""
    entries = []
    for line in text.split("\n"):
        if documents.list_items(line):
            entries.append(line[2:].strip())
        elif entries and line.strip():
            entries[-1] += " " + line.strip()
    return entries


def _file(code):
    return LINES_OF_FILE.sub("", code.strip().replace("\\", "/")).removeprefix("./")


def exists(project, path):
    return path in project.files or any(patterns.matches(file, path) for file in project.files)


def creators(project, task, path):
    """The other unfinished tasks whose `touches` cover the path."""
    return [other for other in project.of_kind("task", *documents.UNFINISHED) if other.path != task.path
            and any(patterns.overlap(path, pattern, ()) for pattern in other.get("touches"))]
