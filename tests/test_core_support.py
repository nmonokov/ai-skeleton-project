"""Shared by the core tests: a temporary project with a git repository, and the command line run in this process."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HARNESS = Path(__file__).resolve().parent.parent / "harness"
sys.path.insert(0, str(HARNESS))
for name in [name for name in os.environ if name.startswith(("CLAUDE", "GIT_"))]:
    del os.environ[name]

import cli  # noqa: E402
import gitrepo  # noqa: E402

CONFIG = {
    "name": "Shop",
    "domains": {"account": "Sign-in and profile", "cart": "Cart and checkout"},
    "checks": [f'"{sys.executable}" check.py'],
}
TASK_OPTIONS = ("--goal", "A customer signs in with a second factor.", "--context", "`src/auth.py`",
                "--step", "Write the code", "--accept", "A wrong code is refused")
PAGE_BODY = """## What it is

{topic} is described here.

## How it works

{topic} works through one function.

## Reuse

None yet.

## Decisions

- {topic} stays small: easier to read.
"""
_template = None


def git(folder, *arguments):
    return subprocess.run(["git", *arguments], cwd=folder, check=True, capture_output=True, encoding="utf-8").stdout.strip()


def _git_settings(folder):
    settings = folder / "gitconfig"
    settings.write_text("[user]\nname = Test\nemail = test@example.invalid\n[core]\nautocrlf = false\n[gc]\nauto = 0\n")
    os.environ.update(GIT_CONFIG_GLOBAL=str(settings), GIT_CONFIG_NOSYSTEM="1", HARNESS_HOME=str(folder / "home"))


def _build_template():
    global _template
    if _template is None:
        # The object is kept in the global: it deletes the folder when it goes away.
        _template = tempfile.TemporaryDirectory(prefix="harness-template-", ignore_cleanup_errors=True)
        base = Path(_template.name)
        _git_settings(base)
        root = base / "main"
        (root / "src").mkdir(parents=True)
        (root / "harness.json").write_text(json.dumps(CONFIG, indent=2), encoding="utf-8")
        (root / "README.md").write_text("# Shop\n", encoding="utf-8")
        (root / "check.py").write_text("import sys\nsys.exit('broken' in open('src/auth.py').read())\n", encoding="utf-8")
        for name in ("auth", "cart", "other"):
            (root / "src" / f"{name}.py").write_text(f"{name} = 1\n", encoding="utf-8")
        git(root, "init", "--quiet", "-b", "main")
        with _chdir(root), contextlib.redirect_stdout(io.TextIOWrapper(io.BytesIO())):
            cli.main(["render"])
        git(root, "add", "-A")
        git(root, "commit", "--quiet", "-m", "start")
    return Path(_template.name)


@contextlib.contextmanager
def _chdir(folder):
    old = os.getcwd()
    os.chdir(folder)
    try:
        yield
    finally:
        os.chdir(old)


class ProjectTest(unittest.TestCase):
    maxDiff = None

    def setUp(self):
        template = _build_template()
        _git_settings(template)
        folder = tempfile.TemporaryDirectory(prefix="harness-test-", ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        self.base = Path(os.path.realpath(folder.name))
        self.root = self.base / "main"
        shutil.copytree(template / "main", self.root)

    def run_cli(self, folder, *arguments, stdin="", session=None):
        """(exit code, standard output, standard error) of `python harness <arguments>`."""
        streams = [io.TextIOWrapper(io.BytesIO(), encoding="utf-8", newline="") for _ in range(2)]
        source = io.TextIOWrapper(io.BytesIO(stdin.encode()), encoding="utf-8")
        old = sys.stdin
        if session:
            os.environ["CLAUDE_CODE_SESSION_ID"] = session
        try:
            sys.stdin = source
            with _chdir(folder), contextlib.redirect_stdout(streams[0]), contextlib.redirect_stderr(streams[1]):
                code = cli.main(list(arguments))
        finally:
            sys.stdin = old
            os.environ.pop("CLAUDE_CODE_SESSION_ID", None)
        output = []
        for stream in streams:
            stream.flush()
            output.append(stream.buffer.getvalue().decode())
        return code, *output

    def ok(self, folder, *arguments, **options):
        code, output, error = self.run_cli(folder, *arguments, **options)
        self.assertEqual(code, 0, f"{arguments}\n{output}{error}")
        return output

    def ok_json(self, folder, *arguments, **options):
        return json.loads(self.ok(folder, *arguments, "--json", **options))

    def refused(self, folder, *arguments, **options):
        code, output, error = self.run_cli(folder, *arguments, **options)
        self.assertEqual(code, 1, f"{arguments}\n{output}{error}")
        return error

    def hook(self, event, folder, session="s1", **payload):
        """The parsed answer of a hook, or None."""
        import hooks
        return hooks.run(event, {"session_id": session, "cwd": str(folder), "hook_event_name": event, **payload})

    def new_task(self, title="Second factor", domain="account", *options, folder=None):
        return self.ok_json(folder or self.root, "task", "new", "--title", title, "--domain", domain, "--kind", "feature",
                            *TASK_OPTIONS, *options)["id"]

    def worktree(self, branch, start="main"):
        path = self.base / branch
        git(self.root, "worktree", "add", "--quiet", "-b", branch, str(path), start)
        return path

    def write(self, folder, path, text):
        file = Path(folder) / path
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_text(text, encoding="utf-8", newline="\n")

    def commit(self, folder, path, text, message="work"):
        self.write(folder, path, text)
        git(folder, "add", "-A")
        git(folder, "commit", "--quiet", "-m", message)

    def new_page(self, folder, slug, topic, *options):
        return self.ok(folder, "kb", "new", slug, "--title", topic, "--summary", f"{topic} in the shop", "--owns", topic,
                       "--body", "-", *options, stdin=PAGE_BODY.format(topic=topic))

    def document(self, folder, identifier):
        """The text of a task or issue, wherever it is."""
        found = [path for path in Path(folder).glob(f"project/*/*/{identifier}*.md")]
        self.assertEqual(len(found), 1, found)
        return found[0].read_text(encoding="utf-8")

    def assert_valid(self, folder):
        code, output, _ = self.run_cli(folder, "check")
        self.assertEqual(code, 0, output)

    def assert_clean(self, folder):
        self.assertEqual(gitrepo.changed_paths(folder), [])
