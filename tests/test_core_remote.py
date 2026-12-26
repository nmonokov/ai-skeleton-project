"""Work from two computers through a bare repository, connecting one, and cleaning up. No network."""

import json
import os
import shutil
import subprocess
import time
import unittest

from test_core_support import HARNESS, ProjectTest, git  # first: it puts the harness on the path

import completion
import gitrepo
import remote
import secretscan
from test_core_guard import SAMPLES


class TwoComputers(ProjectTest):
    def setUp(self):
        super().setUp()
        self.remote = self.base / "remote.git"
        git(self.base, "init", "--quiet", "--bare", "-b", "main", str(self.remote))

    def connect(self):
        self.ok(self.root, "github", "connect", str(self.remote))

    def second_computer(self):
        other = self.base / "other"
        git(self.base, "clone", "--quiet", str(self.remote), str(other))
        return other

    def assert_same_main(self, *folders):
        self.assertEqual({git(folder, "rev-parse", "main") for folder in folders}, {git(self.remote, "rev-parse", "main")})

    def go_offline(self):
        self.remote.rename(self.base / "gone")

    def go_online(self):
        (self.base / "gone").rename(self.remote)

    def test_connect(self):
        self.connect()
        self.assertTrue(json.loads((self.root / "harness.json").read_text(encoding="utf-8"))["push"])
        self.assert_same_main(self.root)
        self.connect()  # a second run changes nothing
        self.assertIn("origin is already", self.refused(self.root, "github", "connect", str(self.base / "x.git")))
        status = self.ok_json(self.root, "github", "status")
        self.assertEqual((status["reachable"], status["ahead"], status["behind"], status["push"]), (True, 0, 0, True))
        self.assertEqual(status["hooks"], {"pre-commit": "missing", "pre-push": "missing"})
        self.assertIn("install-git-hook", self.ok(self.root, "github", "status"))

    def test_connect_refuses(self):
        connect = ("github", "connect")
        self.assertIn("password or token", self.refused(self.root, *connect, "https://me:secret@example.invalid/x.git"))
        self.assertIn("cannot be reached", self.refused(self.root, *connect, str(self.base / "nothing.git")))
        stranger = self.base / "stranger"
        git(self.base, "init", "--quiet", "-b", "main", str(stranger))
        self.commit(stranger, "README.md", "x")
        self.assertIn("not the one of this project", self.refused(self.root, *connect, str(stranger)))
        self.commit(self.root, "src/key.py", SAMPLES["aws"])
        self.commit(self.root, "src/key.py", "gone")
        self.assertIn("src/key.py:1: an AWS key", self.refused(self.root, *connect, str(self.remote)))
        self.assertEqual(git(self.root, "remote"), "")
        self.assertEqual(git(self.remote, "branch"), "")

    def test_ids_and_claims_across_computers(self):
        self.connect()
        other = self.second_computer()
        first = self.new_task()
        self.assertEqual(self.new_task("Totals", "cart", folder=other), "T-0002")
        tree = self.base / "tree"
        git(other, "worktree", "add", "--quiet", "-b", "there", str(tree))
        self.ok(tree, "task", "claim", first)
        self.assertIn("already in progress on branch there", self.refused(self.worktree("here"), "task", "claim", first))
        self.assert_same_main(self.root, other)

    def test_a_push_in_the_same_moment(self):
        self.connect()
        other = self.second_computer()
        self.write(self.root, "src/other.py", "other = 7\n")
        git(self.root, "add", "src/other.py")
        real, calls = remote.push_main, []

        def push_after_the_other(root, config):
            if not calls:
                calls.append(1)
                self.new_task("Totals", "cart", folder=other)
            return real(root, config)

        remote.push_main = push_after_the_other
        try:
            self.assertEqual(self.new_task(), "T-0002")
        finally:
            remote.push_main = real
        self.assertEqual(git(self.root, "status", "--porcelain"), "M  src/other.py")
        self.assert_same_main(self.root)
        self.assert_valid(self.root)

    def test_complete_meets_work_of_the_other_computer(self):
        self.connect()
        other = self.second_computer()
        first = self.new_task()
        tree = self.worktree("work")
        self.ok(tree, "task", "claim", first)
        self.ok(tree, "task", "progress", "--step", "1", "--accept", "1")
        self.commit(tree, "src/auth.py", "auth = 2\n")
        real, calls, runs = remote.push_main, [], []

        def push_after_the_other(root, config):
            if not calls:
                calls.append(1)
                git(other, "pull", "--quiet")
                self.commit(other, "src/cart.py", "cart = 2\n")
                git(other, "push", "--quiet")
            return real(root, config)

        remote.push_main = push_after_the_other
        try:
            completion.complete(tree, first, "Codes.", "nothing new", report=runs.append)
        finally:
            remote.push_main = real
        self.assertEqual(sum(text.startswith("running") for text in runs), 2)
        self.assertEqual((self.root / "src/cart.py").read_text(), "cart = 2\n")
        self.assert_same_main(self.root)
        self.assert_valid(self.root)

    def test_offline_and_back(self):
        self.connect()
        self.go_offline()
        output = self.ok(self.root, "category", "add", "Assets")
        self.assertIn("warning: origin did not answer", output)
        self.assertIn("main has 1 unpushed commits", self.ok(self.root, "next"))
        self.assertIn("main has 1 unpushed commits", self.ok(self.root, "brief"))
        self.assertIn("does not answer", self.ok(self.root, "github", "status"))
        self.go_online()
        self.ok(self.root, "sync")
        self.assert_same_main(self.root)
        self.assertNotIn("unpushed", self.ok(self.root, "next"))

    def test_sync_fetches_also_when_push_is_off(self):
        self.connect()
        config = (self.root / "harness.json").read_text(encoding="utf-8")
        self.commit(self.root, "harness.json", config.replace('"push": true', '"push": false'))
        self.assertIn("push them yourself with git push origin main", self.ok(self.root, "sync"))
        self.assertNotEqual(git(self.root, "rev-parse", "main"), git(self.remote, "rev-parse", "main"))
        git(self.root, "push", "--quiet", "origin", "main")
        other = self.second_computer()
        self.commit(other, "src/cart.py", "cart = 2\n")
        git(other, "push", "--quiet")
        self.assertEqual(self.ok(self.root, "sync"), "main is up to date\n")
        self.assertEqual((self.root / "src/cart.py").read_text(), "cart = 2\n")
        self.go_offline()
        self.assertIn("main was not compared with origin", self.ok(self.root, "sync"))

    def test_histories_that_went_apart(self):
        self.connect()
        other = self.second_computer()
        self.go_offline()
        self.ok(self.root, "category", "add", "Assets")
        self.go_online()
        self.commit(other, "src/cart.py", "cart = 2\n")
        git(other, "push", "--quiet")
        before = git(self.root, "rev-parse", "main")
        for arguments in (("sync",), ("category", "add", "Music")):
            error = self.refused(self.root, *arguments)
            self.assertIn("main went apart: 1 commits exist only here, 1 only on origin", error)
        self.assertEqual(git(self.root, "rev-parse", "main"), before)
        git(self.root, "merge", "--quiet", "--no-edit", "origin/main")
        self.ok(self.root, "sync")
        self.assert_same_main(self.root)

    def test_fast_forward_never_overwrites_work(self):
        self.connect()
        other = self.second_computer()
        self.commit(other, "src/cart.py", "cart = 2\n")
        git(other, "push", "--quiet")
        self.write(self.root, "src/cart.py", "cart = 'mine'\n")
        self.assertIn("cannot move forward", self.refused(self.root, "sync"))
        self.assertEqual((self.root / "src/cart.py").read_text(), "cart = 'mine'\n")

    def test_secrets_stay_here(self):
        self.connect()
        self.commit(self.root, "src/key.py", SAMPLES["google"])
        self.assertIn("main was not pushed, it holds what looks like secrets", self.ok(self.root, "sync"))
        self.assertNotIn("src/key.py", git(self.remote, "ls-tree", "-r", "--name-only", "main"))

    def test_a_value_added_by_the_merge_itself_is_found(self):
        self.commit(self.worktree("side"), "src/auth.py", "side\n")
        self.commit(self.root, "src/auth.py", "main\n")
        gitrepo.run(self.root, "merge", "side", check=False)
        self.commit(self.root, "src/auth.py", f"both\n{SAMPLES['openai']}\n")
        found = secretscan.in_commits(self.root, {"secrets_allowed": []}, "HEAD")
        self.assertEqual([(item.kind, item.path, item.line) for item in found], [("openai", "src/auth.py", 2)])

    def test_a_remote_that_hangs(self):
        os.environ["GIT_SSH_COMMAND"] = "sleep 30 #"
        self.addCleanup(os.environ.pop, "GIT_SSH_COMMAND")
        start = time.monotonic()
        result = gitrepo.run(self.root, "ls-remote", "ssh://example.invalid/x.git", check=False, timeout=1)
        self.assertLess(time.monotonic() - start, 10)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("no answer within 1 s", result.stderr)


HAS_LFS = subprocess.run(["git", "lfs", "version"], capture_output=True).returncode == 0
# What `git lfs install` writes, with the first line shortened.
HOOK_OF_LFS = '#!/bin/sh\ncommand -v git-lfs >/dev/null 2>&1 || { echo >&2 "git-lfs was not found"; exit 2; }\ngit lfs pre-push "$@"\n'


class LargeFiles(ProjectTest):
    """Git LFS keeps large files outside git and uploads them on its own before a push."""

    def setUp(self):
        super().setUp()
        self.remote = self.base / "remote.git"
        git(self.base, "init", "--quiet", "--bare", "-b", "main", str(self.remote))

    def use_lfs(self):
        git(self.root, "lfs", "install", "--local", "--skip-repo")
        self.commit(self.root, "art/.gitattributes", "*.bin filter=lfs diff=lfs merge=lfs -text\n")
        self.commit(self.root, "art/hull.bin", "large\n")

    def uploaded(self):
        return len([path for path in (self.remote / "lfs/objects").rglob("*") if path.is_file()])

    def hook_calls_this_harness(self):
        hook = self.root / ".git/hooks/pre-push"
        text = hook.read_text(encoding="utf-8")
        for name in ("python", "python3"):
            text = text.replace(f"exec {name} harness", f'exec {name} "{HARNESS.as_posix()}"')
        hook.write_text(text, encoding="utf-8", newline="\n")

    @unittest.skipUnless(HAS_LFS, "git-lfs is not installed")
    def test_the_harness_uploads_large_files_before_it_pushes(self):
        self.use_lfs()
        self.ok(self.root, "github", "connect", self.remote.as_uri())
        self.assertEqual(self.uploaded(), 1)
        self.commit(self.root, "art/sail.bin", "large, too\n")
        self.ok(self.root, "category", "add", "Assets")
        self.assertEqual(self.uploaded(), 2)
        self.assertEqual(git(self.root, "rev-parse", "main"), git(self.remote, "rev-parse", "main"))

    @unittest.skipUnless(HAS_LFS, "git-lfs is not installed")
    def test_a_push_by_hand_uploads_them_through_our_hook(self):
        self.use_lfs()
        git(self.root, "remote", "add", "origin", self.remote.as_uri())
        self.ok(self.root, "install-git-hook")
        self.write(self.root, "harness/github.py", "")
        self.write(self.root, ".git/info/exclude", "harness/\n")
        self.ok(self.root, "render")
        self.hook_calls_this_harness()
        git(self.root, "push", "--quiet", "origin", "main:side")
        self.assertEqual(self.uploaded(), 1)

    def without_lfs(self, calls):
        real = gitrepo.run

        def run(folder, *arguments, **options):
            calls.append(arguments)
            if arguments[0] == "lfs":
                return subprocess.CompletedProcess(arguments, 1, "", "git: 'lfs' is not a git command. See 'git --help'.\n")
            return real(folder, *arguments, **options)

        gitrepo.run = run
        self.addCleanup(setattr, gitrepo, "run", real)

    def test_a_missing_program_is_named(self):
        self.commit(self.root, "art/.gitattributes", "*.bin filter=lfs diff=lfs merge=lfs -text\n")
        self.without_lfs([])
        error = self.refused(self.root, "github", "connect", str(self.remote))
        self.assertIn("main was not pushed: the project keeps files in Git LFS, and the program git-lfs is missing", error)
        self.assertEqual(git(self.remote, "branch"), "")

    def test_a_project_without_large_files_never_calls_it(self):
        calls = []
        self.without_lfs(calls)
        self.ok(self.root, "github", "connect", str(self.remote))
        self.assertEqual([call for call in calls if call[0] == "lfs"], [])

    def test_the_hook_of_lfs_gives_way_to_ours(self):
        hooks = self.root / ".git/hooks"
        self.write(hooks, "pre-push", HOOK_OF_LFS)
        self.write(hooks, "post-merge", "#!/bin/sh\ngit lfs post-merge \"$@\"\n")
        self.assertEqual(self.ok_json(self.root, "github", "status")["hooks"]["pre-push"], "outdated")
        self.ok(self.root, "install-git-hook")
        self.assertIn("harness git-hook pre-push", (hooks / "pre-push").read_text(encoding="utf-8"))
        self.assertIn("git lfs post-merge", (hooks / "post-merge").read_text(encoding="utf-8"))
        self.write(hooks, "pre-push", HOOK_OF_LFS + "make release\n")  # more than the one of LFS
        self.assertIn("belongs to something else", self.refused(self.root, "install-git-hook"))


class Cleanup(ProjectTest):
    def finished(self, folder=None):
        found = self.ok_json(folder or self.root, "cleanup")
        return ({item["branch"] for item in found["remove"]}, {item["branch"]: item["reason"] for item in found["keep"]})

    def age(self, *trees):
        """Make the worktrees look unused for long."""
        for tree in trees:
            for file in gitrepo.git_folder(tree).rglob("*"):
                os.utime(file, (0, 0))

    def test_only_what_is_merged_and_unused(self):
        identifier = self.new_task()
        done, running = self.worktree("done"), self.worktree("running")
        self.ok(done, "task", "claim", identifier, session="s1")
        self.ok(done, "task", "progress", "--step", "1", "--accept", "1")
        self.commit(done, "src/auth.py", "auth = 2\n")
        self.assertIn("cleanup --apply", self.ok(done, "task", "complete", "--result", "r", "--no-knowledge", "n",
                                                 session="s1"))
        self.ok(running, "task", "claim", self.new_task("Totals", "cart"))
        fresh, dirty, unmerged, settings, seen = map(self.worktree, ("fresh", "dirty", "unmerged", "settings", "seen"))
        git(self.root, "branch", "plain")
        self.write(dirty, "notes.txt", "x")
        self.commit(unmerged, "src/x.py", "x = 1\n")
        self.write(self.root / ".git/info", "exclude", ".env\nbuild/\n")
        self.write(settings, ".env", "A=1\n")
        self.write(done, "build/x", "x")
        self.age(dirty, unmerged, settings, seen)
        self.hook("UserPromptSubmit", seen, session="s9", prompt="x")
        self.age(seen)

        remove, keep = self.finished()
        self.assertEqual(remove, {"done", "plain"})
        for branch, reason in (("running", "T-0002 is worked on there"), ("fresh", "used in the last 12 hours"),
                               ("dirty", "uncommitted files: notes.txt"), ("unmerged", "1 commits are not in main"),
                               ("settings", "exist nowhere else: .env"), ("seen", "uses it")):
            self.assertIn(reason, keep[branch])
        self.assertIn("run it from the main checkout", self.finished(done)[1]["done"])
        self.assertTrue(done.exists())

        self.age(fresh)
        output = self.ok(self.root, "cleanup", "--apply")
        self.assertIn(f"removed: done in {str(done)}".lower().replace("\\", "/"), output.lower().replace("\\", "/"))
        self.assertEqual({path.name for path in self.base.iterdir()}, {"main", "running", "dirty", "unmerged", "settings",
                                                                       "seen"})
        self.assertEqual(set(git(self.root, "for-each-ref", "--format=%(refname:short)", "refs/heads").split()),
                         {"main", "running", "dirty", "unmerged", "settings", "seen"})

    def test_missing_folder_detached_and_locked(self):
        gone, locked = self.worktree("gone"), self.worktree("locked")
        git(self.root, "worktree", "add", "--quiet", "--detach", str(self.base / "loose"))
        git(self.root, "worktree", "lock", str(locked))
        self.age(locked, self.base / "loose")
        shutil.rmtree(gone)
        remove, keep = self.finished()
        self.assertEqual(remove, {"gone", None})
        self.assertIn("lock", keep["locked"])
        self.ok(self.root, "cleanup", "--apply")
        self.assertEqual(len(gitrepo.worktrees(self.root)), 2)


if __name__ == "__main__":
    unittest.main()
