"""The dashboard's server: projects, endpoints, refusals, one server per computer, documents, git."""

import contextlib
import http.client
import io
import json
import os
import sys
import tempfile
import threading
import time
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock
from urllib.parse import quote

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "harness"))
sys.path.insert(0, str(HERE / "fixtures" / "dashboard"))

import dashboard  # noqa: E402
import demo  # noqa: E402
import gitview  # noqa: E402
import projects  # noqa: E402


def setUpModule():
    """Two projects for all tests here: making their repositories takes seconds on Windows."""
    global BASE, ROOT, SECOND
    temporary = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
    unittest.addModuleCleanup(temporary.cleanup)
    BASE = Path(temporary.name).resolve()
    ROOT = demo.build_project(BASE / "tidewater")
    SECOND = demo.build_project(BASE / "night-market", demo.load_snapshot("second"))


class ServerCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base, cls.root = BASE, ROOT
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.addClassCleanup(folder.cleanup)
        cls.home = Path(folder.name).resolve()
        home = mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": str(cls.base / "claude"), "HARNESS_HOME": folder.name})
        home.start()
        cls.addClassCleanup(home.stop)
        cls.id, cls.second = projects.register(ROOT), projects.register(SECOND)
        cls.server, cls.url = dashboard.open_server(
            snapshot=lambda root: demo.load_snapshot("snapshot" if root == ROOT else "second"))
        cls.addClassCleanup(cls.server.server_close)
        cls.addClassCleanup(cls.server.shutdown)
        threading.Thread(target=cls.server.serve_forever, kwargs={"poll_interval": 0.05}, daemon=True).start()
        cls.port = cls.server.server_address[1]

    def request(self, method, path, body=None, **headers):
        connection = http.client.HTTPConnection("127.0.0.1", self.port, timeout=10)
        try:
            connection.request(method, path, body, {name.replace("_", "-"): value for name, value in headers.items()})
            answer = connection.getresponse()
            return answer.status, answer.read().decode("utf-8"), answer.headers
        finally:
            connection.close()

    def get_json(self, path, **headers):
        status, text, _ = self.request("GET", path, **headers)
        return status, json.loads(text)

    def view(self, name, project=None, **headers):
        return self.get_json(f"/api/project/{quote(project or self.id)}/{name}", **headers)


class EndpointTest(ServerCase):
    def test_snapshot(self):
        self.assertEqual(self.view("snapshot"), (200, demo.load_snapshot()))
        self.assertEqual(self.view("snapshot", self.second), (200, demo.load_snapshot("second")))

    def test_page_files_are_served_with_a_strict_policy(self):
        for path, kind in (("/", "text/html"), ("/app.js", "text/javascript"), ("/markdown.js", "text/javascript"),
                           ("/style.css", "text/css")):
            status, _, headers = self.request("GET", path)
            self.assertEqual((status, headers.get_content_type()), (200, kind))
            self.assertIn("default-src 'none'", headers["Content-Security-Policy"])

    def test_slow_views_answer_at_once_and_fill_in(self):
        for path in ("git", "stats"):
            deadline = time.monotonic() + 15
            status, found = self.view(path)
            while found.get("pending") and time.monotonic() < deadline:
                time.sleep(0.05)
                status, found = self.view(path)
            self.assertEqual(status, 200)
            self.assertIn("available", found, path)

    def test_a_broken_project_is_reported(self):
        views = self.server.projects.views(self.id)
        with mock.patch.object(views, "snapshot", side_effect=ValueError("harness.json is not valid")):
            self.assertEqual(self.view("snapshot"), (500, {"error": "harness.json is not valid"}))
            self.assertEqual(self.view("snapshot", self.second)[0], 200)

    def test_foreign_host_is_refused(self):
        for host in ("evil.example", f"evil.example:{self.port}", "127.0.0.1", "127.0.0.1:1", ""):
            for path in ("/api/projects", f"/api/project/{self.id}/snapshot"):
                status, found = self.get_json(path, Host=host)
                self.assertEqual((status, list(found)), (403, ["error"]), host)
        self.assertEqual(self.view("snapshot", Host=f"localhost:{self.port}")[0], 200)

    def test_only_get_is_answered(self):
        for method in ("POST", "PUT", "DELETE", "PATCH", "OPTIONS"):
            self.assertEqual(self.request(method, "/api/projects", "{}")[0], 405, method)

    def test_unknown_paths(self):
        for path in ("/nothing", "/../dashboard.py", "/harness/dashboard.py", "/web/app.js", "/api/snapshot",
                     f"/api/project/{self.id}", f"/api/project/{self.id}/root", f"/api/project/{self.id}/snapshot/x"):
            self.assertEqual(self.request("GET", path)[0], 404, path)

    def test_a_project_is_named_only_by_its_id(self):
        for name in (str(ROOT), "tidewater", "..", ".", str(self.base / "other"), "C:", "//host/share"):
            address = "/api/project/" + quote(name, safe="") + "/snapshot"
            self.assertEqual(self.request("GET", address)[0], 404, name)


class ProjectTabsTest(ServerCase):
    def tabs(self):
        return {tab["id"]: tab for tab in self.server.projects._read_tabs()["projects"]}

    def test_tabs(self):
        status, found = self.get_json("/api/projects")
        self.assertEqual(status, 200)
        self.assertEqual([(tab["id"], tab["name"]) for tab in found["projects"]],
                         [(self.id, "Tidewater"), (self.second, "Night Market")])
        self.assertEqual(found["projects"][1]["marks"], ["1 blocked task"])

    def test_a_full_session_is_no_business_of_the_owner(self):
        folder = SECOND / ".git" / "harness" / "sessions"
        self.addCleanup(lambda: (folder / "one.json").unlink())
        demo.write(folder / "one.json", json.dumps({"state": "active", "context_share": 0.9,
                                                    "last_seen": datetime.now(timezone.utc).isoformat()}))
        self.assertEqual(self.tabs()[self.second]["marks"], ["1 blocked task"])

    def test_a_broken_project_keeps_its_tab_and_the_others(self):
        broken = self.base / "broken"
        demo.write(broken / "harness.json", '{"name": ')
        name = projects.register(broken)
        tabs = self.tabs()
        self.assertEqual(tabs[name]["marks"], ["cannot be read completely"])
        self.assertEqual(tabs[self.id]["name"], "Tidewater")
        server = dashboard.Projects()
        with self.assertRaisesRegex(dashboard.HarnessError, "not valid JSON"):
            server.views(name).snapshot()
        (broken / "harness.json").unlink()
        self.assertNotIn(name, self.tabs())
        self.assertEqual(self.view("snapshot", name)[0], 404)

    def test_the_real_snapshot_of_a_listed_project(self):
        found = dashboard.Projects().views(self.second).snapshot()
        self.assertEqual((found["name"], len(found["tasks"])), ("Night Market", 4))


class DocumentTest(ServerCase):
    def read(self, path):
        return self.view("document?path=" + path)

    def test_documents_are_readable(self):
        status, found = self.read("project/knowledge/world/tides.md")
        self.assertEqual(status, 200)
        self.assertIn("sine curve", found["text"])

    def test_a_running_task_is_read_from_its_worktree(self):
        path = "project/tasks/in-progress/T-0007-cargo-hold-and-weight.md"
        (self.root / ".claude/worktrees/cargo-hold" / path).write_text("newer", encoding="utf-8")
        self.assertEqual(self.read(path)[1], {"path": path, "text": "newer", "truncated": False,
                                              "worktree": "cargo-hold"})

    def test_traversal_and_other_files_are_refused(self):
        (self.base / "secret.md").write_text("secret", encoding="utf-8")
        (self.root / "src" / "private.md").write_text("secret", encoding="utf-8")
        outside = str(self.base / "secret.md").replace("\\", "/")
        for path in ("", "../secret.md", "project/knowledge/../../secret.md", "project/knowledge/..%2F..%2Fsecret.md", outside,
                     "/" + outside, "//host/share/a.md", "%5C%5Chost%5Cshare%5Ca.md", "knowledge%5C..%5C..%5Csecret.md",
                     "../night-market/project/knowledge/stalls/grid.md", "src/main.py", "src/private.md", ".git/config", ".git/a.md", ".claude/worktrees/storms/a.md",
                     "project/knowledge/world/tides.md::$DATA", "project/knowledge/a.md%00.md"):
            status, found = self.read(path)
            self.assertEqual(status, 403, path)
            self.assertNotIn("text", found, path)

    def test_a_link_out_of_the_project_is_refused(self):
        (self.base / "secret.md").write_text("secret", encoding="utf-8")
        link = self.root / "project/knowledge/link.md"
        try:
            link.symlink_to(self.base / "secret.md")
        except OSError:
            self.skipTest("this account cannot create links")
        self.addCleanup(link.unlink)
        self.assertEqual(self.read("project/knowledge/link.md")[0], 403)

    def test_a_missing_file(self):
        self.assertEqual(self.read("project/knowledge/world/none.md")[0], 404)


class OneServerTest(ServerCase):
    def serve(self, root, port=None):
        """(exit code, standard output, standard error) of `python harness serve` when it does not stay."""
        output, errors = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(errors):
            code = dashboard.serve(root, port)
        return code, output.getvalue(), errors.getvalue()

    @contextlib.contextmanager
    def other_home(self, port=None):
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ, {"HARNESS_HOME": folder}):
            if port:
                (Path(folder) / "dashboard.json").write_text(json.dumps({"port": port}), encoding="utf-8")
            yield Path(folder)

    def test_a_second_start_names_the_running_one_at_its_project(self):
        self.assertEqual(dashboard.open_server(), (None, self.url))
        for root, name in ((ROOT, self.id), (SECOND, self.second), (ROOT / ".claude/worktrees/storms", self.id)):
            code, output, errors = self.serve(root)
            self.assertEqual((code, errors), (0, ""))
            self.assertEqual(output, f"The dashboard already runs: {self.url}?project={name}\n")

    def test_the_page_opens_in_the_browser_only_when_asked(self):
        with mock.patch("dashboard.webbrowser.open") as opened:
            self.serve(ROOT)
            self.assertEqual(opened.call_count, 0)
            with contextlib.redirect_stdout(io.StringIO()):
                dashboard.serve(ROOT, browser=True)
        opened.assert_called_once_with(f"{self.url}?project={self.id}")

    def test_the_port_is_kept_or_replaced(self):
        state = self.home / "dashboard.json"
        self.assertEqual(json.loads(state.read_text(encoding="utf-8")), {"port": self.port})
        with self.other_home(self.port):  # The remembered port belongs to another program now.
            first, _ = dashboard.open_server()
            first.server_close()
            self.assertNotEqual(first.server_address[1], self.port)
            second, _ = dashboard.open_server()
            second.server_close()
            self.assertEqual(second.server_address[1], first.server_address[1])

    def test_a_taken_port_is_an_error(self):
        with self.other_home():
            code, output, errors = self.serve(ROOT, self.port)
        self.assertEqual((code, output), (1, ""))
        self.assertIn("cannot start", errors)


class GitViewTest(ServerCase):
    def test_view(self):
        view = gitview.collect(self.root, demo.load_snapshot()["tasks"])
        self.assertEqual((view["available"], view["main"]), (True, "main"))
        self.assertEqual(gitview.collect(self.root, main="task/T-0009-storms")["main"], "task/T-0009-storms")
        trees = {tree["name"]: tree for tree in view["worktrees"]}
        self.assertEqual(set(trees), {"tidewater", "cargo-hold", "autosave", "storms"})
        self.assertTrue(trees["tidewater"]["is_main"])
        self.assertIn({"status": "??", "path": "notes with spaces.txt"}, trees["tidewater"]["uncommitted"])
        cargo = trees["cargo-hold"]
        self.assertEqual((cargo["task"], cargo["ahead"], cargo["behind"]), ("T-0007", 1, 1))
        self.assertIn({"status": "M", "path": "src/cargo-hold.py"}, cargo["uncommitted"])
        self.assertEqual(view["commits"][0]["subject"], "Entry point")
        self.assertIn("main", view["commits"][0]["refs"])

    def test_a_task_that_takes_over_main_is_left_out_of_the_commits(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
            root = Path(folder)
            demo.git(root, "init", "--quiet", "-b", "main")
            for title in ("Start", "Merge branch 'main' into task-0001", "T-0001 done: Sign-in asks for a code"):
                demo.git(root, "commit", "--quiet", "--allow-empty", "-m", title)
            subjects = [commit["subject"] for commit in gitview.collect(root)["commits"]]
        self.assertEqual(subjects, ["T-0001 done: Sign-in asks for a code", "Start"])

    def test_the_task_is_read_from_the_branch_name(self):
        for branch, task in (("task/T-0007-cargo", "T-0007"), ("task-0018-2", "T-0018"), ("feature/list-0007", None),
                             ("worktree-T-00071", None), (None, None)):
            self.assertEqual(gitview._task_of(branch, {}), task, branch)

    def test_empty_repository_and_no_repository(self):
        empty = self.base / "empty"
        empty.mkdir()
        demo.git(empty, "init", "-q", "-b", "main")
        view = gitview.collect(empty)
        self.assertEqual((view["available"], view["branches"], view["commits"]), (True, [], []))
        with tempfile.TemporaryDirectory() as folder, \
                mock.patch.dict(os.environ, {"GIT_CEILING_DIRECTORIES": str(Path(folder).parent)}):
            view = gitview.collect(folder)
            self.assertFalse(view["available"])
            self.assertTrue(view["error"])

    def test_a_slow_git_is_reported(self):
        with mock.patch.object(gitview.subprocess, "run", side_effect=gitview.subprocess.TimeoutExpired("git", 10)):
            self.assertIn("longer than", gitview.collect(self.root)["error"])


if __name__ == "__main__":
    unittest.main()
