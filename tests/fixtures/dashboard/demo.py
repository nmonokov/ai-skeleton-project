"""Builds two throwaway projects from the fixtures and serves the dashboard for them.

    python tests/fixtures/dashboard/demo.py [--port N] [--empty] [--plain]

The projects, their git repositories, the transcripts and the list of projects live in a temporary folder that is
removed at the end.
"""

import argparse
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[2] / "harness"))

import dashboard  # noqa: E402
import projects  # noqa: E402
import stats  # noqa: E402

EMPTY = {"name": "New project", "root": "", "domains": {}, "tasks": [], "issues": [], "knowledge": [],
         "discovery": [], "sessions": [], "messages": [], "problems": [],
         "context": {"warn_share": 0.65, "handoff_share": 0.75, "window": 200000},
         "categories": [{"name": name, "kind": kind, "parent": None}
                    for name, kind in (("Discovery", "discovery"), ("Ideas", "discovery"), ("Tasks", "implementation"))]}


# The first fixture carries markup in a title and in a document, to show that it stays text.
HOSTILE = (" <img src=x onerror=\\\"document.title='XSS'\\\">", "-img-src-x-onerror-document")


def load_snapshot(name="snapshot", plain=False):
    text = (HERE / f"{name}.json").read_text(encoding="utf-8")
    for part in HOSTILE if plain else ():
        text = text.replace(part, "")
    return json.loads(text)


def moved(value, by):
    """The snapshot with every moment moved by the same time, so that its sessions look alive."""
    if isinstance(value, dict):
        return {key: moved(item, by) for key, item in value.items()}
    if isinstance(value, list):
        return [moved(item, by) for item in value]
    if isinstance(value, str) and re.fullmatch(r"\d{4}-\d\d-\d\dT[\d:]{8}\+00:00", value):
        return (datetime.fromisoformat(value) + by).isoformat()
    return value


def git(cwd, *args):
    settings = ["-c", "user.name=Demo", "-c", "user.email=demo@example.com", "-c", "commit.gpgsign=false",
                "-c", "core.autocrlf=false", "-c", f"core.hooksPath={os.devnull}"]
    subprocess.run(["git", *settings, *args], cwd=cwd, check=True, capture_output=True, stdin=subprocess.DEVNULL)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8", newline="\n")


def build_project(root, snapshot=None):
    """A git repository with the documents of a snapshot and a worktree for each task branch."""
    snapshot = snapshot or load_snapshot()
    items = snapshot["tasks"] + snapshot["issues"] + snapshot["knowledge"] + snapshot["discovery"]
    for item in items:
        written = HERE / "project" / item["path"]
        write(root / item["path"], written.read_text(encoding="utf-8") if written.exists()
              else f"---\ntitle: {item['title']}\n---\n\nA short document of the demo project.\n")
    write(root / "harness.json", json.dumps({key: snapshot[key] for key in ("name", "domains", "categories")}, indent=1))
    git(root, "init", "-q", "-b", "main")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "Project documents")
    for task in snapshot["tasks"]:
        if task["branch"]:
            name = task["branch"].split("-", 2)[2]
            tree = root / ".claude" / "worktrees" / name
            git(root, "worktree", "add", "-q", "-b", task["branch"], str(tree))
            write(tree / "src" / f"{name}.py", "READY = False\n")
            git(tree, "add", ".")
            git(tree, "commit", "-q", "-m", f"{task['id']}: start {task['title'].lower()}")
            write(tree / "src" / f"{name}.py", "READY = True\n")
    write(root / ".git" / "info" / "exclude", ".claude/\n")
    write(root / "src" / "main.py", "print('ahoy')\n")
    git(root, "add", ".")
    git(root, "commit", "-q", "-m", "Entry point")
    write(root / "notes with spaces.txt", "not committed\n")
    return root


def write_sessions(root, snapshot):
    """The live data that a project's hooks leave in its git folder."""
    for number, session in enumerate(snapshot["sessions"]):
        write(root / ".git" / "harness" / "sessions" / f"{number}.json", json.dumps(session))


def transcript_line(moment, session, message=None, usage=None, **extra):
    line = {"type": "assistant" if message else "user", "sessionId": session, "gitBranch": "main",
            "timestamp": moment.isoformat().replace("+00:00", "Z"), "uuid": f"{session}-{moment.timestamp()}-{message}"}
    if message:
        line["message"] = {"id": message, "model": "claude-opus-5-5", "usage": usage}
    return json.dumps({**line, **extra}) + "\n"


def usage(output, fresh=20, written=4_000, read=90_000):
    return {"input_tokens": fresh, "cache_creation_input_tokens": written, "cache_read_input_tokens": read,
            "output_tokens": output}


def build_transcripts(home, root):
    """One transcript per session of the snapshot, with a few agents each."""
    folder = home / max(stats.folder_names(root))
    agents = ("developer", "reviewer", "scout", "perf-reviewer")
    for number, session in enumerate(load_snapshot()["sessions"][:-1]):
        name = session["claude_session_id"]
        start = datetime.fromisoformat(session["started"]).astimezone(timezone.utc)
        lines = [transcript_line(start + timedelta(minutes=5 * i), name, f"{name}-m{i}", usage(700 + 130 * i))
                 for i in range(8 + number)]
        write(folder / f"{name}.jsonl", "".join(lines))
        for run in range(number if session["task"] else 1):
            kind = agents[run % len(agents)] if session["task"] else "scout"
            base = folder / name / "subagents" / f"agent-{number}{run}"
            begun = start + timedelta(minutes=4 + 9 * run)
            write(base.with_suffix(".meta.json"), json.dumps({"agentType": kind, "model": "claude-sonnet-5-5"}))
            write(base.with_suffix(".jsonl"), "".join(
                transcript_line(begun + timedelta(minutes=2 * i), name, f"{base.name}-m{i}", usage(2_600 // (run + 1)))
                for i in range(5)))


def remove(folder):
    def writable(function, path, _):
        os.chmod(path, stat.S_IWRITE)  # Git's object files are read-only on Windows.
        function(path)
    shutil.rmtree(folder, onerror=writable)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--port", type=int)
    parser.add_argument("--empty", action="store_true", help="the first project has no documents yet")
    parser.add_argument("--plain", action="store_true", help="leave out the titles that try to inject markup")
    options = parser.parse_args()
    newest = max(session["last_seen"] for session in load_snapshot()["sessions"])
    by = datetime.now(timezone.utc).replace(microsecond=0) - datetime.fromisoformat(newest)

    def first():
        return EMPTY if options.empty else moved(load_snapshot(plain=options.plain), by)

    def second():
        return moved(load_snapshot("second"), by)

    temporary = Path(tempfile.mkdtemp(prefix="dashboard-demo-")).resolve()
    try:
        os.environ["CLAUDE_CONFIG_DIR"] = str(temporary / "claude")
        os.environ["HARNESS_HOME"] = str(temporary / "home")
        sources = {}
        for name, source in (("tidewater", first), ("night-market", second)):
            root = build_project(temporary / name, source())
            write_sessions(root, source())
            projects.register(root)
            sources[root] = source
        if not options.empty:
            build_transcripts(temporary / "claude" / "projects", temporary / "tidewater")
        # The fixture is read again for every request, so edits to it show up on the page.
        server, url = dashboard.open_server(options.port, lambda root: sources[root]())
        print(f"Demo dashboard: {url}  (Ctrl+C stops it)", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
    finally:
        remove(temporary)


if __name__ == "__main__":
    main()
