"""Knowledge pages and discovery documents: finding the place for a fact, creating a page once."""

import config as configuration
import documents
import similarity
import workspace
from documents import Document
from errors import HarnessError
from project import Change, Project

GOOD_MATCH = 0.5


def where(root, fact):
    """{"advice", "pages", "discovery"} for a fact somebody wants to look up or write down."""
    project = Project.load(root)
    ranked = similarity.rank(project.of_kind("knowledge"), fact)[:5]
    pages = [{"slug": page.slug, "path": page.path, "title": page.get("title"), "summary": page.get("summary"),
              "owns": page.get("owns"), "match": round(share, 2)} for share, page in ranked]
    ideas = [document for document in project.live() if document.kind == "discovery"]
    drafts = [{"path": document.path, "title": document.get("title"), "summary": document.get("summary"),
               "match": round(share, 2)} for share, document in similarity.rank(ideas, fact)[:5]]
    if pages and pages[0]["match"] >= GOOD_MATCH:
        advice = f"put it here: {pages[0]['path']}"
    elif drafts and drafts[0]["match"] >= GOOD_MATCH:
        advice = (f"not built yet: {drafts[0]['path']} covers this idea. Read it and continue it there; a knowledge page "
                  "comes with the task that builds it")
    else:
        domains = ", ".join(project.config["domains"]) or "no domains yet"
        advice = ("no page owns this; if none of the related ones fits: " if pages else "no page yet: ") + \
            f"python harness kb new <domain>/<page> (domains: {domains})"
    return {"advice": advice, "pages": pages, "discovery": drafts}


def new(root, slug, title, summary, owns, sources=(), body=None, distinct=None):
    """Create a page in this checkout. It is committed together with the work it describes."""
    project = Project.load(root)
    domain, _, name = slug.partition("/")
    if not name or documents.slugify(name) != name:
        raise HarnessError(f'"{slug}" is not <domain>/<page> in lowercase words joined with hyphens',
                           f"python harness kb new {domain or '<domain>'}/{documents.slugify(name or title)}")
    if domain not in project.config["domains"]:
        raise HarnessError(f'domain "{domain}" is not registered',
                           f"use one of: {', '.join(project.config['domains'])}; or add it to domains in harness.json")
    path = documents.place("knowledge", f"{slug}.md")
    if path in project.texts:
        raise HarnessError(f"{path} exists already", "edit that page")
    _refuse_duplicate(project, domain, title, summary, owns, distinct)
    if body:
        preamble, sections = documents.split_sections(body)
    else:
        preamble, sections = "", [[section, ""] for section in documents.SECTIONS["knowledge"]]
    page = Document("knowledge", path, {"title": title, "summary": summary, "domain": domain, "owns": list(owns),
                                        "sources": list(sources), "distinct": distinct or ""}, sections, preamble)
    change = Change()
    change.put(page)
    change, after = workspace.with_generated(project, change)
    if body:
        workspace.refuse_new_errors(project, after)
    workspace.apply(root, change)
    return {"slug": slug, "path": path}, [] if body else [f"note: fill in the four sections of {path}"]


def _refuse_duplicate(project, domain, title, summary, owns, distinct):
    pages = project.of_kind("knowledge")
    for page in pages:
        taken = {term.casefold() for term in page.get("owns")} & {term.casefold() for term in owns}
        if taken:
            raise HarnessError(f'[[{page.slug}]] already owns "{", ".join(sorted(taken))}"', f"extend {page.path}")
    if (distinct or "").strip():
        return
    way_out = 'if the topics differ, say how: --distinct "<reason>"'
    part = similarity.owner_of_part([page for page in pages if page.folder == domain], title, owns)
    if part:
        page, term, name = part
        raise HarnessError(f'{page.path} owns "{term}", and "{name}" is about the same', f"extend {page.path}; {way_out}")
    similar = similarity.similar_page(pages, title, summary, owns)
    if similar:
        page, share = similar
        raise HarnessError(f"{page.path} covers nearly the same topic ({share:.0%} of the words): "
                           f"{page.get('title')}. {page.get('summary')}",
                           f"extend {page.path}; {way_out}")


def new_discovery(root, category, title, summary, domain=""):
    """Create a discovery document on the main branch, ready to be written."""
    def build(project):
        found = configuration.find_category(project.config, category)
        if found["kind"] != "discovery":
            raise HarnessError(f"{found['name']} holds tasks, not documents", "python harness task new --help")
        name = documents.slugify(title) or "document"
        path = documents.place("discovery", documents.slugify(found["name"]), f"{name}.md")
        if path in project.texts:
            raise HarnessError(f"{path} exists already", "continue that document or choose another title")
        document = Document("discovery", path, {"title": title, "summary": summary, "status": "draft",
                                                "domain": domain})
        change = Change()
        change.put(document)
        return change, f"Discovery: {title}", {"path": path}

    return workspace.commit_state(root, build)
