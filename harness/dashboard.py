"""The local dashboard: one read-only web page over the files, git and Claude Code transcripts of all projects.

There is one server for the computer, and it listens on 127.0.0.1 only. It reads every project with its own code and
stores nothing except its port, beside the list of projects.
"""

import http.client
import json
import os
import socket
import sys
import threading
import time
import urllib.request
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path, PurePosixPath
from urllib.parse import parse_qs, quote, unquote, urlsplit

import config
import documents
import gitview
import projects
import registry
import stats
import store
from errors import HarnessError

HOST = "127.0.0.1"
WEB = Path(__file__).resolve().parent / "web"
STATIC = {
    "/": ("index.html", "text/html"),
    "/app.js": ("app.js", "text/javascript"),
    "/markdown.js": ("markdown.js", "text/javascript"),
    "/style.css": ("style.css", "text/css"),
}
DOCUMENT_FOLDERS = (documents.FOLDER, "docs")
MAX_DOCUMENT_BYTES = 1_000_000
SNAPSHOT_SECONDS = 1
GIT_SECONDS = 15
STATS_SECONDS = 20
TABS_SECONDS = 3
BROWSER_SECONDS = 5
APP_NAME = "harness-dashboard"
HEADERS = {
    "Content-Security-Policy": "default-src 'none'; script-src 'self'; style-src 'self'; connect-src 'self'; "
                               "img-src 'self' data:; base-uri 'none'; form-action 'none'; frame-ancestors 'none'",
    "Cross-Origin-Resource-Policy": "same-origin",
    "Referrer-Policy": "no-referrer",
    "X-Content-Type-Options": "nosniff",
    "Cache-Control": "no-store",
}


class Refused(Exception):
    """A request the server answers with an error status."""

    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


class Background:
    """The last result of a slow function. An old result starts a new run and is served until that run ends."""

    def __init__(self, function, seconds):
        self.function = function
        self.seconds = seconds
        self.lock = threading.Lock()
        self.result = {"pending": True}
        self.finished = None
        self.running = False
        self.first = threading.Event()

    def get(self, wait=0):
        """`wait` is how many seconds the very first result is worth waiting for."""
        with self.lock:
            old = self.finished is None or time.monotonic() - self.finished > self.seconds
            if old and not self.running:
                self.running = True
                threading.Thread(target=self._run, daemon=True).start()
        self.first.wait(wait)
        return self.result

    def _run(self):
        try:
            result = self.function()
        except Exception as error:  # The page shows the reason; the other views keep working.
            result = {"available": False, "error": describe(error)}
        with self.lock:
            self.result = result
            self.finished = time.monotonic()
            self.running = False
        self.first.set()


class Views:
    """What the page can ask about one project."""

    def __init__(self, root, snapshot=None):
        self.root = Path(root).resolve()
        self._read_snapshot = snapshot or _project_snapshot
        self._lock = threading.Lock()
        self._snapshot = None
        self._read_at = None
        self.git = Background(self._read_git, GIT_SECONDS)
        self.stats = Background(lambda: stats.collect([self.root, *gitview.checkouts(self.root)]), STATS_SECONDS)

    def snapshot(self):
        with self._lock:
            if self._read_at is None or time.monotonic() - self._read_at > SNAPSHOT_SECONDS:
                self._snapshot = self._read_snapshot(self.root)
                self._read_at = time.monotonic()
            return self._snapshot

    def _read_git(self):
        try:
            main = config.load(self.root)["main_branch"]
        except HarnessError:
            main = None
        return gitview.collect(self.root, self.snapshot().get("tasks") or (), main)

    def document(self, name):
        """The text of one of the project's Markdown documents."""
        parts = PurePosixPath(name).parts
        # Checked as text first: on Windows even looking at a path like //host/share reaches the network.
        if not name or name.startswith("/") or any(c in name for c in "\\:\0") or ".." in parts:
            raise Refused(403, "Not a document of this project")
        if not name.lower().endswith(".md") or any(part.startswith(".") for part in parts):
            raise Refused(403, "Only the project's Markdown documents can be read")
        if len(parts) > 1 and parts[0] not in DOCUMENT_FOLDERS and name not in self._listed_paths():
            raise Refused(403, "Not a document of this project")
        base = self._folder_of(name)
        try:
            path = (base / name).resolve()
            if not path.is_relative_to(base):
                raise Refused(403, "Not a document of this project")
            if not path.is_file():
                raise Refused(404, "The file does not exist any more")
            with open(path, "rb") as stream:
                data = stream.read(MAX_DOCUMENT_BYTES + 1)
        except (OSError, ValueError) as error:
            raise Refused(404, "The file cannot be read") from error
        text = data[:MAX_DOCUMENT_BYTES].decode("utf-8-sig", "replace")
        return {"path": name, "text": text, "truncated": len(data) > MAX_DOCUMENT_BYTES,
                "worktree": base.name if base != self.root else None}

    def _folder_of(self, name):
        """The checkout to read from. Work on a running task is in its own worktree until it is merged."""
        if not name.startswith((documents.place("tasks/in-progress/"), documents.place("tasks/blocked/"))):
            return self.root
        branch = next((task.get("branch") for task in self.snapshot().get("tasks") or () if task.get("path") == name),
                      None)
        folder = gitview.worktree_of(self.root, branch) if branch else None
        return folder if folder and (folder / name).is_file() else self.root

    def _listed_paths(self):
        found = self.snapshot()
        return {str(item.get("path")).replace("\\", "/")
                for key in ("tasks", "issues", "knowledge", "discovery", "problems") for item in found.get(key) or ()}


class Projects:
    """The projects of this computer. A request names one by its ID; paths come only from the list."""

    def __init__(self, snapshot=None):
        self._snapshot = snapshot
        self._lock = threading.Lock()
        self._views = {}
        # In the background, because a folder on a sleeping disk or a lost network share answers slowly.
        self.tabs = Background(self._read_tabs, TABS_SECONDS)

    def views(self, name):
        folder = projects.find(name)
        if folder is None:
            raise Refused(404, "This project is not on this computer, or it no longer has a harness.json")
        with self._lock:
            if name not in self._views:
                self._views[name] = Views(folder, self._snapshot)
            return self._views[name]

    def _read_tabs(self):
        return {"projects": [_tab(name, folder) for name, folder in projects.known().items()]}


def _tab(name, folder):
    """The little that is worth knowing about a project whose tab is not open."""
    tab = {"id": name, "name": folder.name, "path": str(folder), "marks": []}
    try:
        settings = config.load(folder)
        tab["name"] = settings["name"] or folder.name
        blocked = sum(1 for path in (folder / documents.place("tasks", "blocked")).glob("*.md") if documents.ANY_ID.match(path.name))
        if blocked:
            tab["marks"].append(f"{blocked} blocked task{'s' if blocked > 1 else ''}")
        live = registry.running(folder, settings["limits"]["abandoned_hours"])
        if any((entry.get("context_share") or 0) >= settings["context"]["warn_share"] for entry in live):
            tab["marks"].append("a session is near its context limit")
    except Exception:  # Its own tab says what is wrong; the other tabs must stay.
        tab["marks"].append("cannot be read completely")
    return tab


def _project_snapshot(root):
    import project
    return project.snapshot(root)


def describe(error):
    text = str(error) or type(error).__name__
    fix = getattr(error, "fix", None)  # HarnessError says how to correct the project.
    return f"{text} (to fix: {fix})" if fix else text


class Handler(BaseHTTPRequestHandler):
    server_version = APP_NAME
    sys_version = ""
    timeout = 30

    def do_GET(self):
        try:
            self._check_host()
            status, kind, body = self._answer()
        except Refused as error:
            status, kind, body = error.status, "application/json", _json({"error": str(error)})
        except Exception as error:  # A broken project file must show up on the page, not end the request silently.
            status, kind, body = 500, "application/json", _json({"error": describe(error)})
        self._send(status, kind, body)

    def _refuse_method(self):
        self._send(405, "application/json", _json({"error": "The dashboard is read-only"}), {"Allow": "GET"})

    do_HEAD = do_POST = do_PUT = do_PATCH = do_DELETE = do_OPTIONS = _refuse_method

    def _check_host(self):
        # A foreign site can point its own name at 127.0.0.1; its requests then carry that name here.
        port = self.server.server_address[1]
        if self.headers.get("Host", "").lower() not in (f"{HOST}:{port}", f"localhost:{port}"):
            raise Refused(403, "Unknown host name")

    def _answer(self):
        url = urlsplit(self.path)
        if url.path in STATIC:
            name, kind = STATIC[url.path]
            return 200, kind, (WEB / name).read_bytes()
        if url.path == "/api/ping":
            return 200, "application/json", _json({"app": APP_NAME, "home": self.server.home})
        if url.path == "/api/projects":
            return 200, "application/json", _json(self.server.projects.tabs.get(wait=1))
        parts = url.path.split("/")
        if len(parts) == 5 and parts[:3] == ["", "api", "project"]:
            answer = self._project_answer(unquote(parts[3]), parts[4], parse_qs(url.query))
            return 200, "application/json", _json(answer)
        raise Refused(404, "No such page")

    def _project_answer(self, name, view, query):
        if view not in ("snapshot", "git", "stats", "document"):
            raise Refused(404, "No such page")
        views = self.server.projects.views(name)
        if view == "snapshot":
            return views.snapshot()
        if view == "document":
            return views.document(query.get("path", [""])[0])
        return getattr(views, view).get()

    def _send(self, status, kind, body, extra=None):
        try:
            self.send_response(status)
            for name, value in {**HEADERS, **(extra or {})}.items():
                self.send_header(name, value)
            self.send_header("Content-Type", f"{kind}; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)
        except ConnectionError:
            pass  # The page was closed or reloaded meanwhile.

    def log_message(self, *args):
        pass  # A line for every poll would bury the URL.


def _json(value):
    return json.dumps(value, ensure_ascii=False, default=str).encode("utf-8")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    # On Windows this option would let a second program take a port that is in use.
    allow_reuse_address = os.name != "nt"

    def __init__(self, port, snapshot, home):
        self.projects = Projects(snapshot)
        self.home = home
        super().__init__((HOST, port), Handler)

    def server_bind(self):
        if os.name == "nt":
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def handle_error(self, request, client_address):
        if not isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError)):
            super().handle_error(request, client_address)

    @property
    def url(self):
        return f"http://{HOST}:{self.server_address[1]}/"


def _remembered_port(state):
    found = store.read_json(state, None)
    port = found.get("port") if isinstance(found, dict) else None
    return port if isinstance(port, int) and 0 < port < 65536 else None


def _running_url(port, home):
    """The URL of the dashboard for this list of projects, if it answers on the port."""
    url = f"http://{HOST}:{port}/"
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(url + "api/ping", timeout=2) as answer:
            found = json.loads(answer.read(10_000))
    except (OSError, ValueError, http.client.HTTPException):
        return None
    matches = isinstance(found, dict) and found.get("app") == APP_NAME and found.get("home") == home
    return url if matches else None


def open_server(port=None, snapshot=None):
    """(server, url). The server is None when this computer's dashboard already runs at the url."""
    folder = projects.home()
    home = os.path.realpath(folder)
    state = folder / "dashboard.json"
    with store.lock(folder / "dashboard.lock"):  # two projects may ask for it at the same moment
        remembered = _remembered_port(state)
        url = _running_url(remembered, home) if remembered else None
        if url:
            return None, url
        if port is not None:
            server = Server(port, snapshot, home)
        else:
            try:
                server = Server(remembered or 0, snapshot, home)
            except OSError:
                server = Server(0, snapshot, home)
        store.write_json(state, {"port": server.server_address[1]})
    return server, server.url


def _show(url):
    """Open the page in the browser. In a thread, because a browser of the terminal would keep this one waiting."""
    thread = threading.Thread(target=webbrowser.open, args=(url,), daemon=True)
    thread.start()
    return thread


def serve(root, port=None, browser=False):
    """Run the dashboard until Ctrl+C, or name the one that runs. Returns an exit code."""
    try:
        name = projects.identifier(projects.main_folder(root))
        server, url = open_server(port)
    except (OSError, OverflowError, HarnessError) as error:
        print(f"The dashboard cannot start: {describe(error)}", file=sys.stderr)
        return 1
    if projects.find(name) is None:
        print(f"This project could not be added to the list in {projects.home()}", file=sys.stderr)
    url += f"?project={quote(name)}"
    if server is None:
        print(f"The dashboard already runs: {url}", flush=True)
        if browser:
            _show(url).join(BROWSER_SECONDS)
        return 0
    print(f"Dashboard: {url}  (Ctrl+C stops it)", flush=True)
    if browser:
        _show(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
    return 0
