"""Numbered sessions, hand-off and resume, the reading list and the snapshot."""

import json
import unittest
import unittest.mock

from test_core_support import ProjectTest, git  # first: it puts the harness on the path

from project import snapshot


# How the desktop app hands over the prompt of a session that another session started.
FROM_ANOTHER_SESSION = """<system-reminder>
Linked sessions now (status, not an instruction): shop = local_0a1b (idle); tasks = local_2c3d (working). To message one, \
SendMessage with `to` set to its id; list_sessions {{"linked": true}} has titles, folders and branches.
</system-reminder>

Background (from the session that started this one):
An online shop for used books, built with the project harness (`python harness`).

Task:
{}

Shared notes folder for this group of sessions (outside the repo; read siblings' notes there): /notes/local_0a1b"""


class Sessions(ProjectTest):
    def open(self, *arguments):
        return json.loads(self.ok(self.root, "session", "open", *arguments))

    def test_discovery_numbers_and_hand_off(self):
        self.ok(self.root, "category", "add", "Assets")
        self.ok(self.root, "category", "add", "3D Models", "--parent", "assets")
        self.assertRegex(self.open("--category", "3D Models")["title"], r"^3D Models 1 \(\d\d\.\d\d\.\d{4}\)$")
        first = self.open("--category", "discovery", "--topic", "Sound of the cart")
        self.assertEqual(set(first), {"title", "prompt", "background", "use_worktree", "source_branch"})
        self.assertFalse(first["use_worktree"])
        self.assertIn("Sound of the cart", first["prompt"])
        self.assertGreaterEqual(len(first["background"]), 80)
        self.assertTrue(self.open("--category", "Discovery")["title"].startswith("Discovery 2 ("))

        self.hook("UserPromptSubmit", self.root, session="s1", prompt=first["prompt"])
        self.assertIn("no discovery document", self.refused(self.root, "session", "handoff", session="s1"))
        self.assertIn("a category other than Tasks", self.refused(self.root, "session", "open", "--category", "Ideas", "--task",
                                                                  "T-0001"))
        path = self.ok_json(self.root, "discovery", "new", "--category", "Discovery", "--title", "Sound", "--summary",
                            "How it sounds", session="s1")["path"]
        self.write(self.root, path, (self.root / path).read_text(encoding="utf-8") + "\n## Ideas\n\nA bell.\n")
        self.hook("PostToolUse", self.root, session="s1", tool_name="Edit", tool_input={"file_path": str(self.root / path)})
        self.assertIn("not committed yet", self.refused(self.root, "session", "handoff", session="s1"))
        git(self.root, "commit", "--quiet", "-am", "idea")
        output = self.ok(self.root, "session", "handoff", session="s1")
        self.assertIn(f"session open --category Discovery --document {path}", output)
        third = self.open("--category", "Discovery", "--document", path)
        self.assertTrue(third["title"].startswith("Discovery 3 ("))
        self.assertIn(path, third["prompt"])
        self.assert_valid(self.root)

    def test_a_note_instead_of_a_document(self):
        opened = self.open("--category", "Discovery")
        self.assertIn(".claude/rules/harness.md", opened["prompt"])
        self.hook("UserPromptSubmit", self.root, session="s1", prompt=opened["prompt"])
        self.assertIn("the limit is 1000", self.refused(self.root, "session", "handoff", "--note", "x" * 1001, session="s1"))
        note = 'Settled: "one bell" & $HOME.\nOpen: how loud?'
        output = self.ok(self.root, "session", "handoff", "--note", note, session="s1")
        self.assertIn("python harness session open --category Discovery --after discovery-1 --start", output)
        following = self.open("--category", "Discovery", "--after", "discovery-1", "--topic", "Sound")
        self.assertIn(note, following["prompt"])
        self.assertIn("left no note", self.refused(self.root, "session", "open", "--category", "Ideas", "--after", "discovery-2"))

    def test_a_category_session_hands_over_its_job(self):
        self.ok(self.root, "category", "add", "Assets")
        self.ok(self.root, "category", "add", "Music", "--parent", "Assets")
        words = "You are the category session {}. Load the skill category-session and wait for the owner."
        for name, starter in (("Assets", "Main session: start"), ("Music", 'Session of the category "Assets": start')):
            self.hook("UserPromptSubmit", self.root, session=name, prompt=words.format(name))
            self.assertIn(f"Job: category session of {name}. Start its numbered sessions", self.ok(self.root, "brief", session=name))
            found = self.ok_json(self.root, "session", "handoff", session=name)
            key = f"category-{name.lower()}-2"
            self.assertIn(starter, found["message"])
            self.assertIn(f'title "{name}", use_worktree false, prompt "{found["prompt"]}"', found["message"])
            self.assertEqual(found["command"], f"cd '{self.root}'; claude --name '{name}' '{found['prompt']}'")
            self.assertEqual(self.ok_json(self.root, "session", "handoff", session=name), found)  # one successor
            self.hook("UserPromptSubmit", self.root, session=f"{name}2", prompt=found["prompt"])
            self.assertIn(f"brief --session {key}", self.ok(self.root, "session", "prompt", key))
            self.assertIn(f"Job: category session of {name}.", self.ok(self.root, "brief", session=f"{name}2"))
            self.assertIn(f"category-{name.lower()}-3", self.ok(self.root, "session", "handoff", session=f"{name}2"))
        self.assertTrue(self.open("--category", "Assets")["title"].startswith("Assets 1 ("))

    def test_a_category_session_started_by_another_session(self):
        words = ("You are the category session Tasks. Load the skill `category-session` and wait for the owner. Start nothing "
                 "by yourself on this first turn.")
        self.hook("UserPromptSubmit", self.root, session="t", prompt=FROM_ANOTHER_SESSION.format(words))
        self.assertIn("Session: Tasks\nJob: category session of Tasks.", self.ok(self.root, "brief", session="t"))
        self.assertEqual([entry["title"] for entry in snapshot(self.root)["sessions"]], ["Tasks"])

        # The main session only talks about such a session.
        for number, prompt in enumerate(('Start one with "You are the category session Ideas. Load the skill ..."',
                                         FROM_ANOTHER_SESSION.format("Say how the category session Ideas is doing."))):
            self.hook("UserPromptSubmit", self.root, session=f"m{number}", prompt=prompt)
            self.assertNotIn("Job:", self.ok(self.root, "brief", session=f"m{number}"))

    def in_the_app(self, session, *arguments):
        """(exit code, output, error) of `session open` called by a session that the desktop app runs."""
        with unittest.mock.patch.dict("os.environ", CLAUDE_CODE_HOST_SESSION_ID=f"local_{session}"):
            return self.run_cli(self.root, "session", "open", *arguments, session=session)

    def lead(self, category):
        self.hook("UserPromptSubmit", self.root, session=category, prompt=FROM_ANOTHER_SESSION.format(
            f"You are the category session {category}. Load the skill category-session and wait for the owner."))

    def test_in_the_app_only_its_category_session_opens_a_numbered_one(self):
        self.new_task()
        self.ok(self.root, "category", "add", "Music")  # added later than the others
        self.hook("UserPromptSubmit", self.root, session="m", prompt="How far are we?")
        for category in ("Tasks", "Music", "Ideas"):
            self.lead(category)
        for caller in ("m", "Ideas"):
            code, output, error = self.in_the_app(caller, "--category", "Tasks", "--task", "T-0001")
            self.assertEqual((code, output), (1, ""))
            self.assertIn('only the category session "Tasks" opens', error)
            self.assertIn('pass the request to the session "Tasks" with SendMessage: take the task T-0001', error)
            self.assertIn('click the card that waits in "Tasks"', error)
        self.assertIn('to the session "Tasks" with SendMessage: take the next task', self.in_the_app("m", "--category", "tasks")[2])
        self.assertIn('to the session "Music" with SendMessage: start a session about a bell',
                      self.in_the_app("Tasks", "--category", "Music", "--topic", "a bell")[2])

        opened = self.in_the_app("Music", "--category", "Music")  # and no number was used up
        self.assertEqual(opened[0], 0, opened[2])
        self.assertTrue(json.loads(opened[1])["title"].startswith("Music 1 ("))
        self.assertEqual(self.in_the_app("Tasks", "--category", "Tasks")[0], 0)
        self.hook("UserPromptSubmit", self.root, session="n", prompt=json.loads(opened[1])["prompt"])
        self.assertIn("only the category session", self.in_the_app("n", "--category", "Music")[2])

    def test_a_missing_category_session_comes_first(self):
        self.hook("UserPromptSubmit", self.root, session="m", prompt="How far are we?")
        prompt = self.ok_json(self.root, "session", "handoff", session="m")["prompt"]
        self.hook("UserPromptSubmit", self.root, session="m2", prompt=prompt)
        code, _, error = self.in_the_app("m2", "--category", "Ideas")
        self.assertEqual(code, 1)
        self.assertIn('start the category session "Ideas" first', error)

    def test_a_caller_the_harness_cannot_place_is_not_held_up(self):
        self.assertEqual(self.in_the_app("nobody", "--category", "Ideas")[0], 0)  # it has no entry
        self.hook("UserPromptSubmit", self.root, session="x", prompt="Go on.")
        self.assertEqual(self.in_the_app("x", "--category", "Ideas")[0], 0)  # it may be the session of Ideas itself
        self.lead("Ideas")
        error = self.in_the_app("x", "--category", "Ideas")[2]
        self.assertIn("If this is that session, the owner writes here: You are the category session Ideas.", error)
        self.hook("UserPromptSubmit", self.root, session="x", prompt="You are the category session Ideas.")
        self.assertEqual(self.in_the_app("x", "--category", "Ideas")[0], 0)
        # In the terminal nothing nests, so any session in the main checkout opens one.
        self.assertEqual(self.run_cli(self.root, "session", "open", "--category", "Discovery", session="Ideas")[0], 0)

    def test_the_main_session_hands_over_its_job_after_a_task(self):
        identifier = self.new_task()
        self.hook("UserPromptSubmit", self.root, session="m", prompt="How far are we?")
        tree = self.worktree("one")
        self.ok(tree, "task", "claim", identifier, session="m")
        self.assertIn("is not claimed by this branch", self.refused(self.root, "session", "handoff", session="m"))
        self.ok(tree, "task", "progress", "--step", "1", "--accept", "1", session="m")
        self.ok(tree, "task", "complete", "--result", "Codes.", "--no-knowledge", "nothing new", session="m")
        self.assertIn("Please open a new session in the project folder", self.ok(self.root, "session", "handoff", session="m"))

    def test_the_main_session_hands_over_its_job(self):
        self.hook("UserPromptSubmit", self.root, session="m", prompt="How far are we?")
        self.write(self.root, "src/auth.py", "auth = 2\n")
        self.hook("PostToolUse", self.root, session="m", tool_name="Edit", tool_input={"file_path": str(self.root / "src/auth.py")})
        output = self.ok(self.root, "session", "handoff", "--note", "The owner wants a sale.", session="m")
        self.assertIn("Please open a new session in the project folder", output)
        self.assertIn(f"cd '{self.root}'; claude --name 'Shop' '", output)
        prompt = self.ok(self.root, "session", "prompt", "main-2")
        self.assertIn("You are the main session of the project Shop", prompt)
        self.assertIn("The owner wants a sale.", prompt)
        self.assertIn("did not commit them: src/auth.py", prompt)
        self.hook("UserPromptSubmit", self.root, session="m2", prompt="Do what it prints: python harness session prompt main-2")
        self.assertIn("Job: main session: overview", self.ok(self.root, "brief", session="m2"))

    def test_all_categories_but_tasks_are_told_the_same(self):
        self.ok(self.root, "category", "add", "Odds and ends", "--parent", "Ideas")
        tree = self.worktree("one")
        self.ok(tree, "task", "claim", self.new_task("Load", "cart", "--touches", "src/cart.py"), session="t1")
        for category in ("Discovery", "Odds and ends"):
            opened = self.open("--category", category)
            self.assertFalse(opened["use_worktree"])
            self.assertIn("make whatever files the topic needs", opened["prompt"])
            self.hook("UserPromptSubmit", self.root, session=category, prompt=opened["prompt"])
            brief = self.ok(self.root, "brief", session=category)
            self.assertIn("Work: free, in the main checkout", brief)
            self.assertIn("Taken by T-0001: src/cart.py", brief)
        self.assertNotIn("Work: free", self.ok(tree, "brief", session="t1"))

        def edit(path):
            answer = self.hook("PostToolUse", self.root, session="Discovery", tool_name="Write",
                               tool_input={"file_path": str(self.root / path)})
            return answer["hookSpecificOutput"]["additionalContext"] if answer else ""

        self.assertEqual(edit("src/other.py"), "")
        self.assertIn("src/cart.py belongs to the session", edit("src/cart.py"))
        self.assertEqual(edit("src/cart.py"), "")  # said once

    def test_tasks_without_overlap_are_no_warning(self):
        self.ok(self.worktree("one"), "task", "claim", self.new_task("Load", "cart"), session="t1")
        self.new_task("Totals", "cart")
        self.new_task("Avatar", "account")
        error = self.run_cli(self.root, "session", "open", "--category", "Tasks", "--task", "T-0002")[2]
        self.assertTrue(error.startswith("warning: overlaps with T-0001"), error)
        self.assertIn("\nwithout overlap: T-0003 (Avatar)\n", error)

    def test_next_without_tasks_points_to_a_discovery(self):
        step = self.ok_json(self.root, "next")
        self.assertEqual(step["reason"], "nothing is planned; a discovery finds out what to build")
        self.assertIn("session open --category", step["command"])

    def test_task_hand_off_and_resume(self):
        identifier = self.new_task()
        first = self.open("--category", "Tasks")
        self.assertRegex(first["title"], r"^Task 0001 \(")
        self.assertEqual((first["use_worktree"], first["source_branch"]), (True, "main"))
        self.assertIn("already has the session", self.refused(self.root, "session", "open", "--category", "Tasks", "--task",
                                                              identifier))
        one = self.worktree("one")
        self.hook("UserPromptSubmit", one, session="s1", prompt=first["prompt"])
        self.assertIn("claim T-0001", self.ok(one, "brief", session="s1"))
        self.ok(one, "task", "claim", identifier, session="s1")
        self.assertIn("Progress of T-0001 is empty", self.refused(one, "session", "handoff", session="s1"))
        self.ok(one, "task", "progress", "--text", "Form done. Next: check the code.")
        self.commit(one, "src/auth.py", "auth = 2\n")
        self.assertIn("newer than Progress", self.refused(one, "session", "handoff", session="s1"))
        two = self.worktree("early", "one")
        self.assertIn("still being worked on", self.refused(two, "task", "claim", identifier, "--resume"))
        self.ok(one, "task", "progress", "--text", "Code done. Next: tests.")
        output = self.ok(one, "session", "handoff", session="s1")
        self.assertIn("session open --category Tasks --task T-0001", output)
        self.assertEqual(self.ok_json(self.root, "next")["action"], "resume")

        second = self.open("--category", "Tasks", "--task", identifier)
        self.assertTrue(second["title"].startswith("Task 0001-2 ("))
        self.assertEqual(second["source_branch"], "one")
        self.assertIn("--resume", second["prompt"])
        wrong = self.worktree("wrong")
        self.assertIn("does not contain the work of one", self.refused(wrong, "task", "claim", identifier, "--resume"))
        two = self.worktree("two", "one")
        self.hook("UserPromptSubmit", two, session="s2", prompt=second["prompt"])
        self.ok(two, "task", "claim", identifier, "--resume", session="s2")
        text = self.document(two, identifier)
        self.assertIn("branch: two", text)
        self.assertIn("Code done. Next: tests.", text)
        self.assertIn("held by branch two", self.refused(one, "task", "progress", identifier, "--text", "x"))
        self.ok(two, "task", "progress", "--step", "1", "--accept", "1")
        self.ok(two, "task", "complete", "--result", "Codes.", "--no-knowledge", "nothing new")
        self.assertEqual((self.root / "src/auth.py").read_text(), "auth = 2\n")
        self.assertIn("T-0001 is finished", self.refused(two, "session", "handoff", session="s2"))
        states = {entry["title"].split(" (")[0]: entry["state"] for entry in snapshot(self.root)["sessions"]}
        self.assertEqual((states["Task 0001"], states["Task 0001-2"]), ("handed-off", "finished"))

    def test_the_line_the_owner_runs_in_a_terminal(self):
        """`--foreground` prepares the session and prints how to start it; nothing is run."""
        self.new_task()
        found = json.loads(self.ok(self.root, "session", "open", "--category", "Tasks", "--foreground", "--json"))
        tree = self.root / ".claude/worktrees/task-0001"
        self.assertEqual((found["key"], found["branch"], found["output"]), ("task-0001", "task-0001", None))
        self.assertEqual(git(tree, "branch", "--show-current"), "task-0001")
        self.assertRegex(found["command"], r"^cd '[^']+'; claude --name 'Task 0001 \([\d.]+\)' '[^'\"$`]+'$")
        self.assertIn("claim T-0001", self.ok(tree, "session", "prompt", "task-0001"))
        self.hook("UserPromptSubmit", tree, session="s1", prompt=found["command"].split("' '")[1].rstrip("'"))
        self.assertIn("Session: Task 0001 (", self.ok(tree, "brief", session="s1"))

        topic = 'Sound: "loud", $HOME & `more`\nor less'
        output = self.ok(self.root, "session", "open", "--category", "Discovery", "--topic", topic, "--foreground")
        self.assertIn(f"cd '{self.root}'; claude --name 'Discovery 1 (", output)
        self.assertNotIn("loud", output)  # what a shell could change stays out of the line
        self.assertIn(topic, self.ok(self.root, "session", "prompt", "discovery-1"))
        self.assertIn("no session x", self.refused(self.root, "session", "prompt", "x"))

    def test_abandoned_task_is_offered(self):
        import registry
        identifier = self.new_task()
        self.ok(self.worktree("one"), "task", "claim", identifier, session="s1")
        self.assertEqual(self.ok_json(self.root, "next")["action"], "none")
        registry.update(self.root, "session-s1", last_seen="2020-01-01T00:00:00+00:00")
        step = self.ok_json(self.root, "next")
        self.assertEqual((step["action"], step["task"]), ("resume", identifier))

    def test_context_lists_the_domain_first_and_history_second(self):
        self.new_page(self.root, "cart/total", "totals")
        self.new_page(self.root, "account/mfa", "second factor")
        self.write(self.root, "project/knowledge/account/mfa.md", (self.root / "project/knowledge/account/mfa.md").read_text(
            encoding="utf-8").replace("None yet.", "See [[cart/total]]."))
        git(self.root, "add", "-A")
        git(self.root, "commit", "--quiet", "-m", "pages")
        self.ok(self.root, "issue", "new", "--title", "Slow", "--domain", "account", "--severity", "minor", "--problem",
                "p", "--evidence", "e", "--why-not-now", "w")
        self.ok(self.root, "issue", "new", "--title", "Dark", "--domain", "account", "--severity", "minor", "--problem",
                "q", "--evidence", "e", "--why-not-now", "w")
        self.ok(self.root, "issue", "close", "I-0002", "--resolution", "A lamp was off")
        found = self.ok_json(self.root, "context", self.new_task())
        self.assertEqual([item["path"] for item in found["first"]],
                         ["project/tasks/planned/T-0001-second-factor.md", "src/auth.py", "project/knowledge/account/mfa.md",
                          "project/knowledge/cart/total.md"])
        self.assertEqual([item["path"] for item in found["open"]], ["project/issues/open/I-0001-slow.md"])
        self.assertEqual([item["path"] for item in found["second"]], ["project/issues/closed/I-0002-dark.md"])
        self.assertIn("Open issues of the domain, to know about:\n- project/issues/open/I-0001-slow.md: Slow (minor)",
                      self.ok(self.root, "context", "T-0001"))

    def test_context_lists_everything_the_task_names(self):
        self.new_page(self.root, "cart/total", "totals")
        git(self.root, "add", "-A")
        git(self.root, "commit", "--quiet", "-m", "page")
        document = self.ok_json(self.root, "discovery", "new", "--category", "Ideas", "--title", "Codes", "--summary", "s")["path"]
        self.new_task("Make codes", "account", "--touches", "src/codes.py")
        task = self.new_task("Ask", "account", "--context", "[[discovery/ideas/codes]]: rules 2 and 5", "--context",
                             "[[cart/total]]", "--context", "`src/codes.py`", "--context", "https://example.org/totp",
                             "--depends-on", "T-0001")
        self.assertEqual(self.ok(self.root, "context", task).split("\n\n")[0].split("\n"), [
            "Read first:", "- project/tasks/planned/T-0002-ask.md: Ask (the task)", "- src/auth.py (named in Context)",
            f"- {document}: Codes (named in Context): rules 2 and 5",
            "- project/knowledge/cart/total.md: totals (named in Context)",
            "- src/codes.py (named in Context, does not exist yet)", "- https://example.org/totp (named in Context)"])

    def test_snapshot_shows_the_state_of_the_branch(self):
        identifier = self.new_task("Second factor", "account", "--step", "Test it")
        tree = self.worktree("one")
        self.ok(tree, "task", "claim", identifier, session="s1")
        self.ok(tree, "task", "progress", "--step", "1")
        found = json.loads(json.dumps(snapshot(self.root)))
        self.assertEqual(set(found), {"name", "root", "domains", "tasks", "issues", "knowledge", "discovery", "sessions",
                                      "categories", "context", "messages", "problems"})
        task = found["tasks"][0]
        self.assertEqual((task["status"], task["branch"], task["steps_done"], task["steps_total"]),
                         ("in-progress", "one", 1, 2))
        self.assertEqual((found["sessions"][0]["task"], found["sessions"][0]["claude_session_id"]), (identifier, "s1"))
        self.assertEqual(found["problems"], [])


if __name__ == "__main__":
    unittest.main()
