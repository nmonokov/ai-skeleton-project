"""The life of a task and of an issue, on real repositories."""

import subprocess
import sys
import unittest

from test_core_support import HARNESS, ProjectTest, git


class Planning(ProjectTest):
    def test_new_task_is_committed_and_leaves_other_work_alone(self):
        self.write(self.root, "src/auth.py", "auth = 2\n")
        self.write(self.root, "src/new.py", "new = 1\n")
        git(self.root, "add", "src/new.py")
        identifier = self.new_task()
        self.assertEqual(identifier, "T-0001")
        self.assertEqual(sorted(git(self.root, "show", "--name-only", "--format=", "HEAD").split()),
                         ["project/MASTER.md", "project/tasks/planned/T-0001-second-factor.md"])
        self.assertEqual(git(self.root, "status", "--porcelain").split("\n"), ["M src/auth.py", "A  src/new.py"])
        self.assertIn("T-0001", (self.root / "project/MASTER.md").read_text(encoding="utf-8"))
        self.assert_valid(self.root)

    def test_new_task_goes_through_the_validator(self):
        base = ("task", "new", "--title", "X", "--kind", "fix")
        self.assertIn("not registered", self.refused(self.root, *base, "--domain", "billing", "--goal", "g", "--context",
                                                     "`a`", "--step", "s", "--accept", "a"))
        self.assertIn('"Goal" is missing', self.refused(self.root, *base, "--domain", "cart"))
        eight = [word for number in range(8) for word in ("--step", f"step {number}")]
        self.assertIn("limit is 7", self.refused(self.root, *base, "--domain", "cart", "--goal", "g", "--context", "`a`",
                                                 "--accept", "a", *eight))
        self.assert_clean(self.root)

    def test_body_from_stdin_and_from_a_discovery_document(self):
        document = self.ok_json(self.root, "discovery", "new", "--category", "Ideas", "--title", "Sound", "--summary",
                                "How it sounds")["path"]
        self.assertEqual(document, "project/discovery/ideas/sound.md")
        body = "## Goal\n\nHear it.\n\n## Context\n\n- `src/cart.py`\n\n## Steps\n\n- [ ] One\n\n## Acceptance\n\n- [ ] Loud\n"
        self.ok(self.root, "task", "new", "--title", "Звук корзины", "--domain", "cart", "--kind", "feature", "--body", "-",
                "--from", document, stdin=body)
        self.assertIn("tasks: [T-0001]", (self.root / document).read_text(encoding="utf-8"))
        self.assertIn("## Context\n\n- [[discovery/ideas/sound]]\n- `src/cart.py`\n\n## Steps", self.document(self.root, "T-0001"))
        self.new_task("Louder", "cart", "--from", document, "--context", "[[discovery/ideas/sound]]: rule 2")
        self.assertEqual(self.document(self.root, "T-0002").count("[[discovery/ideas/sound]]"), 1)
        self.new_task("Softer", "cart", "--from", document, "--context", f"`{document}`: rule 3")
        self.assertNotIn("[[discovery", self.document(self.root, "T-0003"))
        self.assertTrue((self.root / "project/tasks/planned/T-0001-звук-корзины.md").exists())
        self.assert_valid(self.root)
        self.assert_clean(self.root)

    def test_refuses_dirty_paths_and_a_main_checkout_elsewhere(self):
        document = self.ok_json(self.root, "discovery", "new", "--category", "Ideas", "--title", "Sound", "--summary", "s")
        path = document["path"]
        self.write(self.root, path, (self.root / path).read_text(encoding="utf-8") + "\nMore.\n")
        options = ("task", "new", "--title", "X", "--domain", "cart", "--kind", "fix", "--goal", "g", "--context",
                   "`src/`", "--step", "s", "--accept", "a")
        self.assertIn("uncommitted changes", self.refused(self.root, *options, "--from", path))
        git(self.root, "commit", "--quiet", "-am", "more")
        git(self.root, "switch", "--quiet", "-c", "side")
        error = self.refused(self.root, *options)
        self.assertIn("is on side, not on main", error)
        self.assertIn("switch main", error)

    def test_split(self):
        steps = [word for number in range(1, 5) for word in ("--step", f"More {number}")]
        first = self.new_task("Big", "account", *steps, "--accept", "It is fast")
        second = self.ok_json(self.root, "task", "split", first, "--title", "Rest", "--goal", "The rest.", "--steps", "4,5",
                              "--acceptance", "2")["id"]
        self.assertNotIn("More 4", self.document(self.root, first))
        rest = self.document(self.root, second)
        self.assertIn("- [ ] More 4\n", rest)
        self.assertIn("- [ ] It is fast", rest)
        self.assertIn(f"depends_on: [{first}]", rest)
        self.assertIn("waits for T-0001", self.refused(self.worktree("w"), "task", "claim", second))
        self.assert_valid(self.root)

    def test_split_moves_details(self):
        body = ("## Goal\n\nCodes.\n\n## Context\n\n- `src/auth.py`\n\n## Details\n\n| Code | Lives |\n|---|---|\n| mail | 10 min |\n\n"
                "- Six digits\n- Five tries,\n  then a new code\n\n## Steps\n\n- [ ] Send\n- [ ] Check\n- [ ] Lock\n\n"
                "## Acceptance\n\n- [ ] It arrives\n- [ ] It locks\n")
        self.ok(self.root, "task", "new", "--title", "Codes", "--domain", "account", "--kind", "feature", "--body", "-", stdin=body)
        split = ("task", "split", "T-0001", "--goal", "g")
        self.assertIn('"Details" has 3 entries', self.refused(self.root, *split, "--title", "x", "--steps", "3", "--details", "4",
                                                              "--accept", "a"))
        self.assertNotIn("note:", self.ok(self.root, *split, "--title", "Lock", "--steps", "3", "--acceptance", "2", "--details", "3"))
        self.assertIn("| mail | 10 min |\n\n- Six digits\n\n## Steps", self.document(self.root, "T-0001"))
        self.assertIn("## Details\n\n- Five tries,\n  then a new code\n\n## Steps", self.document(self.root, "T-0002"))
        self.assertIn("note: Details stayed in T-0001", self.ok(self.root, *split, "--title", "Check", "--steps", "2", "--accept", "a"))
        self.assertNotIn("## Details", self.document(self.root, "T-0003"))
        self.assert_valid(self.root)


class Claiming(ProjectTest):
    def test_two_worktrees_race_for_one_task(self):
        identifier = self.new_task()
        trees = [self.worktree(f"race-{number}") for number in range(4)]
        runs = [subprocess.Popen([sys.executable, str(HARNESS), "task", "claim", identifier], cwd=tree, encoding="utf-8",
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE) for tree in trees]
        results = [(run.communicate()[1], run.returncode) for run in runs]
        self.assertEqual(sorted(code for _, code in results), [0, 1, 1, 1], results)
        for error, code in results:
            if code:
                self.assertIn("already in progress on branch race-", error)
        winner = next(tree for tree, (_, code) in zip(trees, results) if code == 0)
        self.assertIn(f"branch: {winner.name}", self.document(self.root, identifier))
        self.assertIn(f"branch: {winner.name}", self.document(winner, identifier))
        self.assert_valid(self.root)

    def test_ids_are_unique_when_created_at_once(self):
        trees = [self.root, self.worktree("a"), self.worktree("b")]
        command = [sys.executable, str(HARNESS), "issue", "new", "--title", "Slow", "--domain", "cart", "--severity",
                   "minor", "--problem", "p", "--evidence", "e", "--why-not-now", "w"]
        runs = [subprocess.Popen(command, cwd=tree, stdout=subprocess.PIPE, stderr=subprocess.PIPE) for tree in trees]
        for run in runs:
            output = run.communicate()
            self.assertEqual(run.returncode, 0, output)
        self.assertEqual(sorted(path.name[:6] for path in (self.root / "project/issues/open").iterdir()),
                         ["I-0001", "I-0002", "I-0003"])

    def test_claim_needs_its_own_branch(self):
        first, second = self.new_task(), self.new_task("Other", "cart")
        self.assertIn("not worked on in main", self.refused(self.root, "task", "claim", first))
        tree = self.worktree("a")
        self.ok(tree, "task", "claim", first)
        self.assertIn("already holds T-0001", self.refused(tree, "task", "claim", second))

    def test_claim_with_uncommitted_work_says_to_sync(self):
        identifier = self.new_task()
        tree = self.worktree("a", "main~1")
        self.write(tree, "src/other.py", "other = 2\n")
        self.assertIn("python harness sync", self.ok(tree, "task", "claim", identifier))
        git(tree, "commit", "--quiet", "-am", "work")
        self.assertIn("sync", self.refused(tree, "task", "progress", "--text", "x"))
        self.ok(tree, "sync")
        self.ok(tree, "task", "progress", "--text", "Half done. Next: the other half.")
        self.assertIn("Half done", self.document(tree, identifier))

    def test_overlap_warns_and_tells_the_other_session(self):
        first = self.new_task("Login", "account", "--touches", "src/**")
        second = self.new_task("Cart", "cart", "--touches", "src/cart.py")
        third = self.new_task("Text", "cart")
        self.ok(self.worktree("a"), "task", "claim", first, session="sa")
        output = self.ok(self.worktree("b"), "task", "claim", second, session="sb")
        self.assertIn("warning: overlaps with T-0001 (Login)", output)
        self.assertIn("src/cart.py meets src/**", output)
        self.assertIn(f"without overlap: {third}", output)
        answer = self.hook("UserPromptSubmit", self.base / "a", session="sa", prompt="go on")
        self.assertIn("T-0002 (Cart) was started on branch b", answer["hookSpecificOutput"]["additionalContext"])

    def test_block_unblock_release_cancel(self):
        identifier = self.new_task()
        tree = self.worktree("a")
        self.ok(tree, "task", "claim", identifier)
        self.ok(tree, "task", "progress", "--text", "Half done.\n\nNext: wait for the key.")
        self.ok(tree, "task", "block", identifier, "--reason", "No key: ask the bank")
        text = self.document(tree, identifier)
        self.assertIn("Half done.", text)
        self.assertIn('reason: "No key: ask the bank"', text)
        self.assertIn("is blocked", self.refused(tree, "task", "complete", "--result", "r"))
        self.assert_valid(self.root)
        self.ok(tree, "task", "unblock", identifier)
        self.assertIn("in-progress", self.ok(tree, "task", "progress", "--step", "1", "--json"))
        self.assertIn("keeps its commits", self.ok(tree, "task", "release", identifier))
        text = self.document(self.root, identifier)
        self.assertNotIn("branch:", text)
        self.assertNotIn("## Progress", text)
        waiting = self.new_task("Later", "cart", "--depends-on", identifier)
        self.assertIn("T-0002 depends on", self.refused(self.root, "task", "cancel", identifier, "--reason", "no"))
        self.ok(self.root, "task", "cancel", waiting, "--reason", "not needed")
        self.ok(self.root, "task", "cancel", identifier, "--reason", "not needed")
        self.assert_valid(self.root)
        self.assert_clean(self.root)

    def test_push(self):
        remote = self.base / "remote.git"
        git(self.base, "init", "--quiet", "--bare", "-b", "main", str(remote))
        config = (self.root / "harness.json").read_text(encoding="utf-8")
        self.commit(self.root, "harness.json", config.replace("{", '{"push": true,', 1))
        self.assertIn("there is no remote origin", self.ok(self.root, "category", "add", "Assets"))
        git(self.root, "remote", "add", "origin", str(remote))
        self.new_task()
        self.assertEqual(git(remote, "rev-parse", "main"), git(self.root, "rev-parse", "main"))

    def test_next(self):
        self.assertEqual(self.ok_json(self.root, "next")["action"], "none")
        first = self.new_task()
        self.new_task("Later", "cart", "--depends-on", first)
        step = self.ok_json(self.root, "next")
        self.assertEqual((step["action"], step["task"]), ("claim", first))
        self.assertIn("session open", step["command"])
        tree = self.worktree("a")
        self.ok(tree, "task", "claim", first)
        self.assertEqual(self.ok_json(tree, "next")["action"], "continue")
        self.assertEqual(self.ok_json(self.root, "next")["action"], "none")


class Issues(ProjectTest):
    OPTIONS = ("issue", "new", "--domain", "cart", "--severity", "minor", "--evidence", "e", "--why-not-now", "w")

    def test_similar_issues_are_shown_and_an_issue_is_closed(self):
        self.ok(self.root, *self.OPTIONS, "--title", "Cart total wrong", "--problem", "The total ignores the discount.")
        output = self.ok(self.root, *self.OPTIONS, "--title", "Wrong cart total", "--problem", "Discount ignored in total.")
        self.assertIn("similar open issues: I-0001", output)
        self.ok(self.root, "issue", "close", "I-0002", "--resolution", "Duplicate of I-0001")
        self.assertTrue(list((self.root / "project/issues/closed").glob("I-0002*")))
        self.assert_valid(self.root)


class CommitTitles(ProjectTest):
    """A list of commits says what happened, not only that something did."""

    def last(self, folder):
        return git(folder, "log", "-1", "--format=%s")

    def test_every_change_of_a_task_says_what_it_was(self):
        identifier = self.new_task("He walks with the pistol lowered", "account", "--step", "Test it")
        self.assertEqual(self.last(self.root), f"{identifier} planned: He walks with the pistol lowered")
        tree = self.worktree("one")
        self.ok(tree, "task", "claim", identifier)
        self.assertEqual(self.last(self.root), f"{identifier} started: He walks with the pistol lowered")
        self.ok(tree, "task", "progress", "--step", "1")
        self.assertEqual(self.last(tree), f"{identifier}: Write the code")
        self.ok(tree, "task", "progress", "--text", "- Done: the `pistol` hangs at the hip. State: tests are red.\n- Next: x")
        self.assertEqual(self.last(tree), f"{identifier}: The pistol hangs at the hip")
        self.ok(tree, "task", "progress", "--text", "Much is done. Next: x.", "--title", "Pistol stays lowered on stairs")
        self.assertEqual(self.last(tree), f"{identifier}: Pistol stays lowered on stairs")
        self.ok(tree, "task", "progress", "--step", "1", "--step", "2", "--accept", "1", "--text", "Go on.")
        self.assertEqual(self.last(tree), f"{identifier}: Write the code, Test it")
        self.ok(tree, "task", "block", identifier, "--reason", "The owner has to try how the lowered pistol feels on a "
                "gamepad before anybody goes on with this")
        title = self.last(self.root)
        self.assertTrue(title.startswith(f"{identifier} blocked: The owner has to try how the lowered pistol"), title)
        self.assertTrue(title.endswith("\u2026") and len(title) <= 80, title)
        self.ok(tree, "task", "unblock", identifier)
        self.assertEqual(self.last(self.root), f"{identifier} unblocked: He walks with the pistol lowered")

    def test_a_finished_task_is_named_by_its_title(self):
        identifier = self.new_task("Sign-in asks for a code")
        tree = self.worktree("one")
        self.ok(tree, "task", "claim", identifier)
        self.ok(tree, "task", "progress", "--step", "1", "--accept", "1")
        self.ok(tree, "task", "complete", "--result", "Codes come by email. They live ten minutes.", "--no-knowledge", "n")
        self.assertEqual(self.last(self.root), f"{identifier} done: Sign-in asks for a code")
        self.assertEqual(git(self.root, "log", "-1", "--format=%s", "HEAD^2"), f"{identifier}: Codes come by email")


if __name__ == "__main__":
    unittest.main()
