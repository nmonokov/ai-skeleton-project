"""Issues: problems found on the way that the current task could not fix."""

import documents
import store
import tasks
import workspace
from documents import Document, place
from project import Change
from similarity import similar_issues


def new(root, title, domain, severity, problem, evidence, why_not_now, found_in=""):
    def build(project):
        identifier = project.next_id("issue")
        issue = Document("issue", place("issues", "open", tasks.file_name(identifier, title)), {
            "id": identifier, "title": title, "domain": domain, "severity": severity, "found_in": found_in,
            "created": store.now(),
        }, [["Problem", problem], ["Evidence", evidence], ["Why not fixed now", why_not_now]])
        change = Change()
        change.put(issue)
        similar = [f"{other.get('id')} ({other.get('title')})"
                   for other in similar_issues(project.of_kind("issue", "open"), title, problem)]
        return change, f"{identifier} reported: {title}", {"id": identifier, "path": issue.path, "similar": similar}

    return workspace.commit_state(root, build)


def close(root, identifier, resolution):
    def build(project):
        issue = project.issue(identifier, "open")
        old, issue.path = issue.path, issue.path.replace("/issues/open/", "/issues/closed/")
        issue.headers["closed"] = store.now()
        issue.set_section("Resolution", resolution)
        change = Change()
        change.put(issue, old)
        return change, f"{identifier} closed: {documents.headline(resolution)}", {"id": identifier, "path": issue.path}

    return workspace.commit_state(root, build)
