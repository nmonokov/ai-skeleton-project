"""Headers, patterns, the knowledge rules, every check of the validator, the upgrade."""

import os
import shutil
import unittest
from unittest import mock

from test_core_support import HARNESS, PAGE_BODY, ProjectTest, git  # first: it puts the harness on the path

import documents
import headers
import patterns
import references
import store
from errors import HarnessError


class Headers(unittest.TestCase):
    def test_round_trip(self):
        values = {"plain": "Second factor", "colon": "a: b", "hash": "a #b", "empty": "", "none": [], "dash": "- x",
                  "quote": 'say "x"', "apostrophe": "it's", "lines": "a\nb", "path": "C:\\x", "russian": "Звук: да",
                  "date": "2026-12-22T10:00:00+01:00", "spaces": " x ", "list": ["a, b", "", "x]y", "T-0001", "it's"]}
        self.assertEqual(headers.parse(headers.dump(values)), values)

    def test_other_ways_to_write_it(self):
        text = "a: 'it''s'  # note\nb:\n  - one\n  - \"two: 2\"\nc: [x, 'y, z'] # note\n# note\nd: text # note"
        self.assertEqual(headers.parse(text), {"a": "it's", "b": ["one", "two: 2"], "c": ["x", "y, z"], "d": "text"})

    def test_errors_name_the_line(self):
        for text, message in (("a: 1\na: 2", "line 3: `a` is given twice"), ("a: [x", "expected , or ]"), ("a: [", "no closing ]"),
                              ("nonsense", "line 2: expected"), ('a: "x', "broken double-quoted"), ("- x", "without a list")):
            with self.assertRaises(headers.HeaderError) as caught:
                headers.parse(text)
            self.assertIn(message, str(caught.exception))

    def test_document_round_trip(self):
        text = "---\nid: T-0001\ntitle: X\nfixes: [I-0001]\n---\n\n## Goal\n\nDo it.\n\n```\n## not a section\n```\n\n## Steps\n\n- [ ] One\n"
        document = documents.parse("project/tasks/planned/T-0001-x.md", text)
        self.assertEqual([name for name, _ in document.sections], ["Goal", "Steps"])
        self.assertEqual(document.text(), text)
        self.assertEqual(documents.parse(document.path, text.replace("\n", "\r\n").replace("\r\n", "\n")).text(), text)


class References(unittest.TestCase):
    def test_entries_of_context(self):
        text = ("- [[account/mfa#codes|the page]]: codes,\n  see [[cart/total]]\n- `src/a.py:12`, `src/b.py` and [[discovery/ideas/sound]]\n"
                "- https://example.org\n\n- `src/c/`")
        task = documents.Document("task", "x", {}, [["Context", text]])
        self.assertEqual([(entry.path, entry.note) for entry in references.context(task)], [
            ("project/knowledge/account/mfa.md", "codes, see [[cart/total]]"), ("src/a.py", ""), ("src/b.py", ""),
            ("project/discovery/ideas/sound.md", ""), ("", "https://example.org"), ("src/c/", "")])

    def test_blocks(self):
        text = "Intro\nmore\n\n| a |\n|---|\n\n- one\n  - nested\n\n  more\n- two\n1. three\n\n```\n- code\n\nx\n```\n"
        self.assertEqual([block.strip() for block in documents.blocks(text)],
                         ["Intro\nmore", "| a |\n|---|", "- one\n  - nested\n\n  more", "- two", "1. three",
                          "```\n- code\n\nx\n```"])
        self.assertEqual(documents.blocks(""), [])


class Patterns(unittest.TestCase):
    def test_matches(self):
        for path, pattern, expected in (("src/a/b.py", "src/**", True), ("src/b.py", "src/**/b.py", True),
                                        ("src/a/b.py", "src/*.py", False), ("src/a/b.py", "src/a", True),
                                        ("src/ab.py", "src/a", False), ("CLAUDE.md", "**/CLAUDE.md", True)):
            self.assertEqual(patterns.matches(path, pattern), expected, (path, pattern))

    def test_overlap(self):
        self.assertTrue(patterns.overlap("src/**", "src/api/new.py", set()))
        self.assertTrue(patterns.overlap("src/*.py", "**/auth.py", {"src/auth.py"}))
        self.assertFalse(patterns.overlap("src/*.py", "src/*.js", {"src/auth.py"}))


class Lock(ProjectTest):
    def test_a_left_over_lock_file_does_not_block(self):
        path = self.base / "x.lock"
        path.write_text("left by a crash")
        with store.lock(path, timeout=0.2):
            with self.assertRaises(HarnessError):
                with store.lock(path, timeout=0.1):
                    pass
        with store.lock(path, timeout=0.2):
            pass


class Knowledge(ProjectTest):
    def test_one_topic_one_page(self):
        self.ok(self.root, "kb", "new", "account/mfa", "--title", "Second factor at sign-in", "--summary",
                "How a customer confirms sign-in with a code", "--owns", "TOTP", "--owns", "recovery codes", "--body", "-",
                stdin=PAGE_BODY.format(topic="Second factor"))
        self.assert_valid(self.root)
        self.assertIn("put it here: project/knowledge/account/mfa.md", self.ok(self.root, "where", "recovery codes expire in a year"))
        self.assertIn("no page yet", self.ok(self.root, "where", "currency rounding"))
        base = ("kb", "new", "account/codes", "--owns", "sign-in codes")
        similar = ("--title", "Sign-in code", "--summary", "How the customer confirms the sign-in with a code")
        self.assertIn('already owns "totp"', self.refused(self.root, "kb", "new", "cart/x", "--title", "Rounding",
                                                          "--summary", "s", "--owns", "totp"))
        error = self.refused(self.root, *base, *similar)
        self.assertIn("project/knowledge/account/mfa.md covers nearly the same topic", error)
        self.assertIn('--distinct "<reason>"', error)
        output = self.ok(self.root, *base, *similar, "--distinct", "Codes on paper, not in an app")
        self.assertIn("fill in the four sections", output)
        self.assertIn("distinct: \"Codes on paper, not in an app\"",
                      (self.root / "project/knowledge/account/codes.md").read_text(encoding="utf-8"))
        self.assertIn("not registered", self.refused(self.root, "kb", "new", "billing/x", "--title", "t", "--summary", "s",
                                                     "--owns", "o"))


    def test_a_page_about_a_term_that_another_page_owns(self):
        self.ok(self.root, "kb", "new", "account/passwords", "--title", "Passwords", "--summary",
                "How a password is stored and compared", "--owns", "password", "--owns", "salt", "--body", "-",
                stdin=PAGE_BODY.format(topic="A stored text"))
        page = ("kb", "new", "account/password-storage", "--title", "Password storage")
        for summary, owned in (("Where and how the shop stores passwords", "password storage"), ("Where it is kept", "hash of a password"),
                               ("Hashing with scrypt for each user", "hashing"), ("Where passwords are kept", "storage")):
            error = self.refused(self.root, *page, "--summary", summary, "--owns", owned)
            self.assertIn('project/knowledge/account/passwords.md owns "password"', error)
            self.assertIn('--distinct "<reason>"', error)
        self.ok(self.root, "kb", "new", "account/profile", "--title", "Profile picture", "--summary",
                "Sizes and formats a customer may upload", "--owns", "avatar")
        self.ok(self.root, "kb", "new", "cart/lock", "--title", "Password of a shared cart", "--summary",
                "Who may open a cart that somebody shared", "--owns", "shared cart")  # another domain
        self.ok(self.root, *page, "--summary", "Where backups lie", "--owns", "password backup", "--distinct", "Backups, not use")

    def test_where_names_ideas_that_are_not_built(self):
        path = self.ok_json(self.root, "discovery", "new", "--category", "Ideas", "--title", "Gift cards", "--summary",
                            "Sell a card that somebody else redeems")["path"]
        output = self.ok(self.root, "where", "gift cards")
        self.assertTrue(output.startswith(f"not built yet: {path} covers this idea"), output)
        self.assertNotIn("kb new", output)
        self.assertIn(f"Discovery documents (ideas, not built yet):\n- {path} (100%): Gift cards.", output)
        self.new_page(self.root, "cart/gift-cards", "gift cards")
        output = self.ok(self.root, "where", "gift cards")
        self.assertIn("put it here: project/knowledge/cart/gift-cards.md", output)
        self.assertIn(path, output)
        self.write(self.root, path, (self.root / path).read_text(encoding="utf-8").replace("draft", "absorbed"))
        self.assertNotIn(path, self.ok(self.root, "where", "gift cards"))


class Checks(ProjectTest):
    def problems(self):
        code, output, _ = self.run_cli(self.root, "check")
        self.assertEqual(code, 1)
        return output

    def test_places_links_copies_and_owners(self):
        long = "The total of a cart is rounded once, after every discount was applied, never per line of the cart."
        self.new_page(self.root, "cart/total", "totals")
        self.new_page(self.root, "account/mfa", "second factor")
        total, mfa = self.root / "project/knowledge/cart/total.md", self.root / "project/knowledge/account/mfa.md"
        total.write_text(total.read_text(encoding="utf-8").replace("None yet.", long), encoding="utf-8")
        mfa.write_text(mfa.read_text(encoding="utf-8")
                       .replace("None yet.", long.replace("once", "one time") + "\n\n[[cart/nothing]] `[[cart/code]]`")
                       .replace("owns: [", "sources: [src/gone.py]\nowns: [Totals, "), encoding="utf-8")
        self.write(self.root, "notes/plan.md", "x")
        self.write(self.root, "project/tasks/planned/step-1/notes.md", "x")
        self.write(self.root, "docs/guide.md", "<!-- ADAPT: name --> and `ADAPT:` in code\n")
        found = self.problems()
        self.assertIn("notes/plan.md: stray Markdown file", found)
        self.assertIn("project/tasks/planned/step-1/notes.md: this is not a place", found)
        self.assertIn("project/knowledge/account/mfa.md: [[cart/nothing]] leads to no document", found)
        self.assertNotIn("cart/code", found)
        self.assertIn('"totals" is already owned by', found)
        self.assertIn("source src/gone.py matches no file", found)
        self.assertRegex(found, r"the paragraph at project/knowledge/cart/total\.md:\d+ repeats project/knowledge/account/mfa\.md:\d+")
        self.assertEqual(found.count("ADAPT: marker is left"), 1)
        self.assertIn("project/knowledge/CONTENTS.md: does not match the documents", found)

    def test_task_rules(self):
        path = f"project/tasks/planned/{self.new_task()}-second-factor.md"
        text = (self.root / path).read_text(encoding="utf-8")
        self.write(self.root, path, text.replace("domain: account", "domain: billing\ncolour: red\ndepends_on: [T-0001, T-9]")
                   .replace("kind: feature", "kind: idea").replace("- [ ] Write", "- Write") + "\n## Progress\n\nx\n")
        self.write(self.root, "project/tasks/planned/T-0001-copy.md", text + "\n" * 130 + "x\n")
        self.write(self.root, "project/issues/open/I-0001-x.md", "no header")
        found = self.problems()
        for message in ('domain "billing" is not registered', "unknown header `colour`", "`kind: idea` is not allowed",
                        '"Steps" has no checkboxes', 'has no section "Progress"', "depends on itself",
                        "depends_on names T-9", "T-0001 exists twice", "the limit is 120", "the file has no header"):
            self.assertIn(message, found)

    def test_details_are_optional_and_limited(self):
        path = f"project/tasks/planned/{self.new_task()}-second-factor.md"
        self.assertNotIn("## Details", (self.root / path).read_text(encoding="utf-8"))
        text = (self.root / path).read_text(encoding="utf-8")
        for lines, message in ((41, '"Details" has 41 lines, the limit is 40'), (0, 'section "Details" is empty')):
            details = "".join(f"- Code {number} is refused\n" for number in range(lines))
            self.write(self.root, path, text.replace("## Steps", f"## Details\n\n{details}\n## Steps"))
            self.assertIn(message, self.problems())
        self.write(self.root, path, text.replace("## Steps", "## Details\n\n| Code | Lives |\n|---|---|\n| mail | 10 min |\n\n## Steps"))
        self.assert_valid(self.root)

    def test_what_context_names_exists(self):
        path = f"project/tasks/planned/{self.new_task()}-second-factor.md"
        text = (self.root / path).read_text(encoding="utf-8")

        def with_context(entry):
            self.write(self.root, path, text.replace("- `src/auth.py`", entry))

        for entry in ("- `src/auth.py:3-9`: the sign-in", "- `src/`", "- `src/*.py`, `check.py` and `./README.md`",
                      "- https://example.org/totp", "- the function `sign_in`"):
            with_context(entry)
            self.assertIn("0 errors, 0 warnings", self.ok(self.root, "check"), entry)
        with_context("- `src/codes.py`: how a code is made")
        self.assertIn("Context names src/codes.py, which does not exist. Fix: correct the path", self.problems())
        with_context("- [[discovery/ideas/nothing]]")
        self.assertIn("[[discovery/ideas/nothing]] leads to no document", self.problems())
        self.assertNotIn("Context names", self.problems())

    def test_context_may_name_a_file_that_another_task_creates(self):
        maker = self.new_task("Make codes", "account", "--touches", "src/codes/**")
        reader = self.new_task("Ask for a code", "account", "--context", "`src/codes/totp.py`")
        output = self.ok(self.root, "check")
        self.assertIn(f"Context names src/codes/totp.py, which does not exist yet; {maker} covers it by `touches`. "
                      f"Fix: add {maker} to depends_on", output)
        between = self.new_task("Store codes", "account", "--depends-on", maker)
        path = next((self.root / "project/tasks/planned").glob(f"{reader}*"))
        path.write_text(path.read_text(encoding="utf-8").replace("created:", f"depends_on: [{between}]\ncreated:"),
                        encoding="utf-8")
        self.ok(self.root, "render")
        self.assertIn("0 errors, 0 warnings", self.ok(self.root, "check"))

    def test_a_running_task_may_delete_what_it_was_told_to_read(self):
        task = self.new_task("Move the sign-in", "account", "--touches", "src/auth.py")
        reader = self.new_task("Read the sign-in", "account")
        tree = self.worktree("w")
        self.ok(tree, "task", "claim", task)
        (tree / "src/auth.py").unlink()
        self.ok(tree, "render")
        code, output, _ = self.run_cli(tree, "check")
        self.assertNotRegex(output, rf"{task}\S*: Context names")
        self.assertRegex(output, rf"warning: \S*{reader}\S*: Context names src/auth.py, which does not exist yet; {task}")

    def test_a_task_and_a_page_may_say_what_their_discovery_document_says(self):
        rule = "A code from the letter is accepted for 30 days after it was printed, once, and never on a new device"
        document = self.ok_json(self.root, "discovery", "new", "--category", "Ideas", "--title", "Codes", "--summary",
                                "How a code reaches the customer")["path"]
        self.write(self.root, document, (self.root / document).read_text(encoding="utf-8")
                   + f"\n| Code | Lives |\n|---|---|\n| mail | 10 min |\n\n1. {rule}.\n")
        self.new_page(self.root, "account/codes", "sign-in code")
        page = self.root / "project/knowledge/account/codes.md"
        page.write_text(page.read_text(encoding="utf-8").replace("None yet.", f"{rule}."), encoding="utf-8")
        self.assertIn(" repeats ", self.problems())  # nothing is planned yet: the page alone owns it
        git(self.root, "add", "-A")
        git(self.root, "commit", "--quiet", "-m", "documents")
        task = self.new_task("Mail", "account", "--from", document, "--detail", "A mailed code lives 10 min, a printed one 30 days",
                             "--accept", "A printed code is refused after 30 days and on its second use")
        self.assert_valid(self.root)
        path = next((self.root / "project/tasks/planned").glob(f"{task}*"))
        path.write_text(path.read_text(encoding="utf-8").replace("- A mailed", f"- {rule}\n- A mailed"), encoding="utf-8")
        self.assertRegex(self.problems(), rf"{task}.* repeats project/|project/.* repeats .*{task}")

    def test_a_task_is_finished_only_by_the_harness(self):
        path = f"project/tasks/planned/{self.new_task()}-second-factor.md"
        text = (self.root / path).read_text(encoding="utf-8")
        (self.root / path).unlink()
        done, canceled = (path.replace("planned", folder) for folder in ("completed", "canceled"))
        self.write(self.root, done, text.replace("- [ ]", "- [x]") + "\n## Result\n\nDone by hand.\n")
        self.ok(self.root, "render")
        self.assertIn("a completed task lacks `branch`, `started`, `finished`, so the harness did not move it here", self.problems())
        (self.root / done).unlink()
        self.write(self.root, canceled, text)
        self.ok(self.root, "render")
        self.assertIn("a canceled task lacks `reason`", self.problems())

    def test_a_clone_without_git_hooks(self):
        self.write(self.root, "harness/x.py", "")
        with mock.patch.dict(os.environ):
            os.environ.pop("CI", None)
            output = self.ok(self.root, "check")
            self.assertIn("warning: .git/hooks: pre-commit and pre-push missing", output)
            self.assertIn("Fix: python harness install-git-hook", output)
            self.assertIn("Run now: python harness install-git-hook", self.ok(self.root, "brief"))
            os.environ["CI"] = "true"
            self.assertNotIn(".git/hooks", self.ok(self.root, "check"))
            self.assertNotIn("install-git-hook", self.ok(self.root, "brief"))
            del os.environ["CI"]
            self.ok(self.root, "install-git-hook")
            self.assertNotIn(".git/hooks", self.ok(self.root, "check"))
            self.assertNotIn("install-git-hook", self.ok(self.root, "brief"))

    def test_configuration(self):
        config = (self.root / "harness.json").read_text(encoding="utf-8")
        self.write(self.root, "harness.json", config.replace('"name"', '"colour": 1, "name"'))
        self.assertIn('unknown key "colour"', self.problems())
        self.write(self.root, "harness.json", config.replace('"Shop"', "5"))
        self.assertIn('"name" must be of type str', self.refused(self.root, "check"))

    def test_line_endings_of_windows(self):
        self.new_task()
        for path in (self.root / "project/MASTER.md", next((self.root / "project/tasks/planned").iterdir())):
            path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
        self.assert_valid(self.root)
        git(self.root, "checkout", "--quiet", ".")
        git(self.root, "config", "core.autocrlf", "true")
        self.new_task("Other", "cart")
        self.assert_valid(self.root)
        self.assert_clean(self.root)


class Upgrade(ProjectTest):
    def test_edited_files_are_reported_and_kept(self):
        skeleton = self.base / "skeleton"
        shutil.copytree(HARNESS, skeleton / "harness", ignore=shutil.ignore_patterns("__pycache__", "web"))
        self.assertIn("harness/cli.py", self.ok(self.root, "upgrade", "--from", str(skeleton)))
        self.assert_valid(self.root)
        self.assertIn("already current", self.ok(self.root, "upgrade", "--from", str(skeleton)))
        self.write(self.root, "harness/errors.py", "edited = 1\n")
        code, output, _ = self.run_cli(self.root, "check")
        self.assertEqual(code, 1)
        self.assertIn("harness/errors.py: a harness file was edited", output)
        self.assertIn("would be lost: harness/errors.py", self.refused(self.root, "upgrade", "--from", str(skeleton)))
        (skeleton / "harness/usage.py").unlink()
        self.ok(self.root, "upgrade", "--from", str(skeleton), "--force")
        self.assertFalse((self.root / "harness/usage.py").exists())
        self.assert_valid(self.root)

    def test_license_of_the_skeleton_travels_with_the_harness(self):
        skeleton = self.base / "skeleton"
        shutil.copytree(HARNESS, skeleton / "harness", ignore=shutil.ignore_patterns("__pycache__", "web"))
        self.write(skeleton, "LICENSE", "first\n")
        self.assertIn("harness/LICENSE", self.ok(self.root, "upgrade", "--from", str(skeleton)))
        self.write(skeleton, "LICENSE", "second\n")
        self.assertIn("replaced: harness/LICENSE\n", self.ok(self.root, "upgrade", "--from", str(skeleton)))
        self.assertEqual((self.root / "harness/LICENSE").read_text(encoding="utf-8"), "second\n")
        self.assertFalse((self.root / "LICENSE").exists())
        self.assertIn("already current", self.ok(self.root, "upgrade", "--from", str(skeleton)))
        self.assert_valid(self.root)


if __name__ == "__main__":
    unittest.main()
