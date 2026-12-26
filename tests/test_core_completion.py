"""Completing a task: the gates, the merge and what happens when main moves."""

import unittest

from test_core_support import ProjectTest, git  # first: it puts the harness on the path

import completion
import gitrepo
from errors import HarnessError


class Completion(ProjectTest):
    def claimed(self, *options, branch="work"):
        identifier = self.new_task("Second factor", "account", *options)
        tree = self.worktree(branch)
        self.ok(tree, "task", "claim", identifier)
        return identifier, tree

    def ticked(self, tree):
        self.ok(tree, "task", "progress", "--step", "1", "--accept", "1", "--text", "Done.")

    def test_from_new_to_merged(self):
        self.ok(self.root, "issue", "new", "--title", "No second factor", "--domain", "account", "--severity", "severe",
                "--problem", "p", "--evidence", "e", "--why-not-now", "w")
        identifier, tree = self.claimed("--fixes", "I-0001", "--touches", "src/auth.py")
        self.commit(tree, "src/auth.py", "auth = 2\n")
        self.ticked(tree)
        self.new_page(tree, "account/mfa", "second factor", "--source", "src/auth.py")
        git(tree, "add", "-A")
        git(tree, "commit", "--quiet", "-m", "page")
        self.write(self.root, "src/other.py", "other = 5\n")  # unrelated work in the main checkout
        git(self.root, "add", "src/other.py")
        output = self.ok(tree, "task", "complete", "--result", "Sign-in asks for a code.")
        self.assertIn("is complete and merged into main", output)
        text = (self.root / "project/tasks/completed/T-0001-second-factor.md").read_text(encoding="utf-8")
        self.assertIn("Sign-in asks for a code.", text)
        self.assertIn("Knowledge: [[account/mfa]]", text)
        self.assertNotIn("## Progress", text)
        self.assertIn(f"tasks: [{identifier}]", (self.root / "project/knowledge/account/mfa.md").read_text(encoding="utf-8"))
        self.assertIn("Fixed by T-0001.", self.document(self.root, "I-0001"))
        self.assertEqual((self.root / "src/auth.py").read_text(), "auth = 2\n")
        self.assertEqual(git(self.root, "status", "--porcelain"), "M  src/other.py")
        self.assertEqual(git(self.root, "log", "-1", "--format=%s"), "T-0001 done: Second factor")
        self.assertIn("mfa", (self.root / "project/knowledge/CONTENTS.md").read_text(encoding="utf-8"))
        self.assert_valid(self.root)

    def test_gates_refuse_and_then_pass(self):
        self.new_page(self.root, "account/sign-in", "password", "--source", "src/auth.py")
        self.write(self.root, "docs/plan.md", "# Plan\n\nThe code comes with T-0001.\n")
        git(self.root, "add", "-A")
        git(self.root, "commit", "--quiet", "-m", "documents")
        identifier, tree = self.claimed()
        self.commit(tree, "src/auth.py", "auth = 'broken'\n")
        before = git(self.root, "rev-parse", "HEAD")

        error = self.refused(tree, "task", "complete")
        self.assertIn('"Steps" 1 is open', error)
        self.assertIn("the result is missing", error)
        self.ticked(tree)
        complete = ["task", "complete", "--result", "Codes."]
        error = self.refused(tree, *complete)
        self.assertIn("no knowledge page was updated", error)
        self.assertIn("kb confirm account/sign-in --task T-0001", error)
        self.assertIn("docs/plan.md:3: The code comes with T-0001.", error)

        self.ok(tree, "kb", "confirm", "account/sign-in", "--task", identifier)
        complete += ["--no-knowledge", "nothing new", "--confirmed", "docs/plan.md"]
        error = self.refused(tree, *complete)
        self.assertIn("failed with exit code 1", error)
        self.assertEqual(git(self.root, "rev-parse", "HEAD"), before)
        self.assert_clean(tree)

        self.commit(tree, "src/auth.py", "auth = 3\n")
        error = self.refused(tree, *complete)
        self.assertIn("kb confirm", error, "a new change of the source voids the confirmation")
        self.ok(tree, "kb", "confirm", "account/sign-in", "--task", identifier)
        self.ok(tree, *complete)
        self.assertIn("nothing to record: nothing new", self.document(self.root, identifier))
        self.assert_valid(self.root)

    def test_the_last_task_absorbs_the_discovery_document(self):
        document = self.ok_json(self.root, "discovery", "new", "--category", "Ideas", "--title", "Codes", "--summary", "s")["path"]
        self.commit(self.root, document, (self.root / document).read_text(encoding="utf-8").replace("draft", "refined"))
        names = [self.new_task(title, "account", "--from", document) for title in ("Send", "Check", "Lock")]
        for number, identifier in enumerate(names[:2]):
            tree = self.worktree(f"w{number}")
            self.ok(tree, "task", "claim", identifier)
            self.ticked(tree)
            output = self.ok(tree, "task", "complete", "--result", "r", "--no-knowledge", "n")
            self.assertNotIn("absorbed", output)
        self.assertIn("status: refined", (self.root / document).read_text(encoding="utf-8"))
        self.ok(self.root, "task", "cancel", names[2], "--reason", "not needed")
        self.assertIn("status: absorbed", (self.root / document).read_text(encoding="utf-8"))
        fourth = self.new_task("Print", "account", "--from", document)
        self.assertIn("status: refined", (self.root / document).read_text(encoding="utf-8"))
        tree = self.worktree("w3")
        self.ok(tree, "task", "claim", fourth)
        self.ticked(tree)
        self.assertIn(f"note: {document} is absorbed, {fourth} was its last task",
                      self.ok(tree, "task", "complete", "--result", "r", "--no-knowledge", "n"))
        self.assertIn("status: absorbed", (self.root / document).read_text(encoding="utf-8"))
        self.assert_valid(self.root)

    def test_a_draft_and_an_idea_nobody_built_stay(self):
        paths = [self.ok_json(self.root, "discovery", "new", "--category", "Ideas", "--title", title, "--summary", title)["path"]
                 for title in ("Codes", "Letters")]
        self.commit(self.root, paths[1], (self.root / paths[1]).read_text(encoding="utf-8").replace("draft", "refined"))
        first, second = (self.new_task(f"Build {path[-10:-3]}", "account", "--from", path) for path in paths)
        tree = self.worktree("w")
        self.ok(tree, "task", "claim", first)
        self.ticked(tree)
        self.ok(tree, "task", "complete", "--result", "r", "--no-knowledge", "n")
        self.ok(self.root, "task", "cancel", second, "--reason", "too dear")
        self.assertIn("status: draft", (self.root / paths[0]).read_text(encoding="utf-8"))
        self.assertIn("status: refined", (self.root / paths[1]).read_text(encoding="utf-8"))

    def test_a_file_that_a_later_task_reads_has_to_be_there(self):
        _, tree = self.claimed("--touches", "src/codes.py")
        self.new_task("Ask", "account", "--context", "`src/codes.py`", "--depends-on", "T-0001")
        self.ok(tree, "sync")
        self.ticked(tree)
        complete = ("task", "complete", "--result", "r", "--no-knowledge", "n")
        self.assertIn("Context names src/codes.py, which does not exist", self.refused(tree, *complete))
        self.commit(tree, "src/codes.py", "codes = 1\n")
        self.ok(tree, *complete)
        self.assertIn("0 errors, 0 warnings", self.ok(self.root, "check"))

    def test_uncommitted_files_are_refused(self):
        _, tree = self.claimed()
        self.write(tree, "src/new.py", "")
        self.assertIn("uncommitted files: src/new.py", self.refused(tree, "task", "complete", "--result", "r"))

    def test_generated_files_never_conflict_but_code_does(self):
        _, tree = self.claimed()
        self.ticked(tree)
        self.new_page(tree, "account/mfa", "second factor")
        self.commit(tree, "src/auth.py", "auth = 2\n")
        self.new_page(self.root, "account/profile", "avatar")
        git(self.root, "add", "-A")
        git(self.root, "commit", "--quiet", "-m", "profile")
        self.new_task("Totals", "account")
        self.assertIn("merged main", self.ok(tree, "sync"))
        contents = (tree / "project/knowledge/CONTENTS.md").read_text(encoding="utf-8")
        self.assertIn("account/mfa", contents)
        self.assertIn("account/profile", contents)
        self.assert_valid(tree)

        self.commit(self.root, "src/auth.py", "auth = 9\n")
        error = self.refused(tree, "task", "complete", "--result", "r")
        self.assertIn("conflicts with this branch in: src/auth.py", error)
        self.assertFalse(gitrepo.merging(tree))
        self.assert_clean(tree)

    def test_main_moves_during_the_checks(self):
        identifier, tree = self.claimed()
        self.ticked(tree)
        self.commit(tree, "src/auth.py", "auth = 2\n")
        runs = []

        def report(text):
            if text.startswith("running"):
                runs.append(text)
                if len(runs) == 1:
                    self.new_task("Totals", "cart")  # documents only: no second run
                    self.commit(self.root, "src/cart.py", "cart = 2\n")  # code: a second run

        completion.complete(tree, identifier, "Codes.", "nothing new", report=report)
        self.assertEqual(len(runs), 2)
        self.assertIn("T-0002", (self.root / "project/MASTER.md").read_text(encoding="utf-8"))
        self.assert_valid(self.root)

    def test_state_commits_during_the_checks_do_not_repeat_them(self):
        identifier, tree = self.claimed()
        self.ticked(tree)
        runs = []

        def report(text):
            if text.startswith("running"):
                runs.append(text)
                self.new_task("Totals", "cart")

        completion.complete(tree, identifier, "Codes.", "nothing new", report=report)
        self.assertEqual(len(runs), 1)
        self.assert_valid(self.root)

    def test_a_dirty_file_in_the_main_checkout_stops_the_merge_only(self):
        identifier, tree = self.claimed()
        self.ticked(tree)
        self.commit(tree, "src/auth.py", "auth = 2\n")
        self.write(self.root, "src/auth.py", "auth = 'mine'\n")
        before = git(tree, "rev-parse", "HEAD")
        with self.assertRaises(HarnessError) as caught:
            completion.complete(tree, identifier, "Codes.", "nothing new", report=lambda text: None)
        self.assertIn("src/auth.py", caught.exception.message)
        self.assertEqual(git(tree, "rev-parse", "HEAD"), before)
        self.assertEqual((self.root / "src/auth.py").read_text(), "auth = 'mine'\n")
        git(self.root, "checkout", "--quiet", "src/auth.py")
        completion.complete(tree, identifier, "Codes.", "nothing new", report=lambda text: None)

    def test_others_hear_that_main_moved(self):
        _, tree = self.claimed()
        self.ticked(tree)
        second = self.new_task("Totals", "cart")
        other = self.worktree("b")
        self.ok(other, "task", "claim", second, session="sb")
        self.ok(tree, "task", "complete", "--result", "Codes.", "--no-knowledge", "nothing new")
        answer = self.hook("PostToolUse", other, session="sb", tool_name="Bash", tool_input={})
        self.assertIn("main moved: T-0001", answer["hookSpecificOutput"]["additionalContext"])


if __name__ == "__main__":
    unittest.main()
