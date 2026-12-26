"""Every Claude Code hook event, with the input Claude Code sends."""

import json
import subprocess
import sys
import unittest

from test_core_support import HARNESS, ProjectTest, git  # first: it puts the harness on the path

import registry


class Hooks(ProjectTest):
    def context(self, answer):
        return answer["hookSpecificOutput"]["additionalContext"] if answer else ""

    def before(self, folder, path, tool="Edit", **payload):
        """The reason of a refusal, or None."""
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        answer = self.hook("PreToolUse", folder, tool_name=tool, tool_input={key: str(folder / path)}, **payload)
        if answer is None:
            return None
        self.assertEqual(answer["hookSpecificOutput"]["permissionDecision"], "deny")
        return answer["hookSpecificOutput"]["permissionDecisionReason"]

    def after(self, folder, path, session="s1", **payload):
        return self.context(self.hook("PostToolUse", folder, session=session, tool_name="Edit",
                                      tool_input={"file_path": str(folder / path)}, **payload))

    def transcript(self, tokens, sidechain=900_000):
        lines = [{"type": "assistant", "isSidechain": False, "message": {"usage": {
                     "input_tokens": 2, "cache_creation_input_tokens": 98, "cache_read_input_tokens": tokens - 100}}},
                 {"type": "assistant", "isSidechain": True, "message": {"usage": {"input_tokens": sidechain}}},
                 {"type": "user", "message": {"content": '"usage"'}}]
        path = self.base / "transcript.jsonl"
        path.write_text("\n".join(map(json.dumps, lines)) + "\n", encoding="utf-8")
        return str(path)

    def test_real_process(self):
        def call(event, text, folder=self.root):
            done = subprocess.run([sys.executable, str(HARNESS), "hook", event], cwd=folder, input=text.encode(),
                                  capture_output=True)
            return done.returncode, done.stdout.decode("utf-8"), done.stderr.decode("utf-8")

        self.new_task("Звук", "cart")
        code, output, _ = call("SessionStart", json.dumps({"session_id": "s", "cwd": str(self.root), "source": "startup"}))
        self.assertEqual(code, 0)
        self.assertIn("Звук", self.context(json.loads(output)))
        code, output, error = call("PreToolUse", "not json")
        self.assertEqual((code, output, error.count("\n")), (0, "", 1))
        (self.root / "harness.json").write_text("{broken", encoding="utf-8")
        code, output, error = call("UserPromptSubmit", json.dumps({"session_id": "s", "cwd": str(self.root)}))
        self.assertEqual((code, output, error.count("\n")), (0, "", 1))
        code, output, error = call("SessionStart", json.dumps({"cwd": str(self.base)}), self.base)
        self.assertEqual((code, output, error), (0, "", ""))

    def test_edits_the_harness_does_not_allow(self):
        identifier = self.new_task()
        path = f"project/tasks/planned/{identifier}-second-factor.md"
        self.assertIsNone(self.before(self.root, path))
        self.assertIsNone(self.before(self.root, "src/new.py", "Write"))
        self.assertIn("generated", self.before(self.root, "project/MASTER.md"))
        self.assertIn("generated", self.before(self.root, "project/knowledge/CONTENTS.md", "Write"))
        self.assertIn("not edited here", self.before(self.root, "harness/cli.py"))
        self.assertIn("not edited here", self.before(self.root, "harness/x.ipynb", "NotebookEdit"))
        for folder, command in (("project/tasks/planned/T-0009-x.md", "task new"), ("project/issues/open/I-0009-x.md", "issue new"),
                                ("project/knowledge/cart/x.md", "kb new"), ("project/discovery/ideas/x.md", "discovery new")):
            self.assertIn(command, self.before(self.root, folder, "Write"))
        self.assertIsNone(self.hook("PreToolUse", self.root, tool_name="Bash", tool_input={"command": "ls"}))

        tree, stale = self.worktree("a"), self.worktree("b")
        self.ok(tree, "task", "claim", identifier)
        running = path.replace("planned", "in-progress")
        self.assertIsNone(self.before(tree, running))
        self.assertIn("held by branch a, this is main", self.before(self.root, running))
        self.assertIn("held by branch a, this is b", self.before(stale, path))
        # The session stands in one checkout and edits a file of another.
        answer = self.hook("PreToolUse", tree, tool_name="Edit", tool_input={"file_path": str(self.root / "project/MASTER.md")})
        self.assertEqual(answer["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_a_broken_document_is_reported_at_once(self):
        path = f"project/tasks/planned/{self.new_task()}-second-factor.md"
        self.assertEqual(self.after(self.root, path), "")
        self.write(self.root, path, (self.root / path).read_text(encoding="utf-8") + "\n## Notes\n\nx\n")
        self.assertIn('unknown section "Notes"', self.after(self.root, path))
        self.write(self.root, "notes.md", "x")
        self.assertIn("stray Markdown file", self.after(self.root, "notes.md"))

    def test_two_sessions_in_one_file_are_both_warned_once(self):
        first, second = self.worktree("a"), self.worktree("b")
        self.assertEqual(self.after(first, "src/auth.py", "sa"), "")
        self.assertIn('also changed by the session "a"', self.after(second, "src/auth.py", "sb"))
        self.assertEqual(self.after(second, "src/auth.py", "sb"), "")
        self.assertIn("has now changed src/auth.py", self.context(self.hook("UserPromptSubmit", first, session="sa",
                                                                            prompt="go on")))
        self.assertEqual(self.context(self.hook("UserPromptSubmit", first, session="sa", prompt="go on")), "")

    def test_a_commit_counts_for_files_that_a_script_changed(self):
        trees = [self.worktree("a"), self.worktree("b")]
        for tree, title in zip(trees, ("First", "Second")):
            self.ok(tree, "task", "claim", self.new_task(title, "cart"), session=tree.name)
            self.write(tree, "src/made.py", "x = 1\n")
            command = "git add src/made.py && git commit -m x -- src/made.py"
            self.assertIsNone(self.hook("PreToolUse", tree, session=tree.name, tool_name="Bash", tool_input={"command": command}))
        for tree, text in zip(trees, ("has now changed src/made.py", "src/made.py was also changed by the session")):
            told = self.hook("PostToolUse", tree, session=tree.name, tool_name="Bash", tool_input={"command": "ls"})
            self.assertIn(text, self.context(told))

    def test_files_of_a_subagent_belong_to_the_session(self):
        tree, elsewhere = self.worktree("a"), self.worktree("agent")
        self.after(tree, "src/auth.py", "sa")
        self.after(elsewhere, "src/cart.py", "sa", agent_id="x", agent_type="developer",
                   context_window={"context_window_size": 1000}, transcript_path=self.transcript(900))
        entry = registry.get(self.root, "session-sa")
        self.assertEqual(entry["files"], ["src/auth.py", "src/cart.py"])
        self.assertEqual((entry["branch"], entry["context_window_size"], entry["context_share"]), ("a", None, None))

    def test_the_main_session_is_never_told_to_hand_off(self):
        def told(session):
            return self.context(self.hook("PostToolUse", self.root, session=session, tool_name="Bash", tool_input={},
                                          transcript_path=self.transcript(155_000)))

        self.hook("UserPromptSubmit", self.root, session="m", prompt="How far are we?")
        self.assertEqual(told("m"), "")
        opened = json.loads(self.run_cli(self.root, "session", "open", "--category", "Discovery")[1])
        self.hook("UserPromptSubmit", self.root, session="n", prompt=opened["prompt"])
        self.assertIn("write the state into the task", told("n"))

    def number(self):
        """Makes s1 a numbered session: only those are told to stop."""
        opened = json.loads(self.run_cli(self.root, "session", "open", "--category", "Discovery")[1])
        self.hook("UserPromptSubmit", self.root, prompt=opened["prompt"])

    def test_context_usage_against_the_reported_window(self):
        self.number()

        def tool(tokens, size=400_000):
            return self.context(self.hook("PostToolUse", self.root, tool_name="Bash", tool_input={},
                                          transcript_path=self.transcript(tokens),
                                          context_window={"context_window_size": size}))

        self.assertEqual(tool(200_000), "")
        self.assertIn("Context 66% used (264,000 of 400,000 tokens). Finish the current piece and start nothing new", tool(264_000))
        self.assertEqual(tool(270_000), "")
        self.assertIn("Hand off now", tool(304_000))
        self.assertEqual(tool(310_000), "")
        self.assertIn("Context 82% used", tool(328_000))
        self.assertEqual(self.hook("UserPromptSubmit", self.root, prompt="x", transcript_path=self.transcript(330_000)), None)
        self.assertEqual(registry.identify(self.root, "s1")["context_share"], 0.825)
        self.assertEqual(tool(100_000), "")  # compacted
        self.assertIn("Context 66% used", tool(264_000))

    def test_context_usage_with_an_assumed_window(self):
        self.number()

        def prompt(tokens):
            return self.context(self.hook("UserPromptSubmit", self.root, prompt="x",
                                          transcript_path=self.transcript(tokens)))

        self.assertIn("assumed from context.window", prompt(140_000))
        self.assertIn("larger than that in fact", prompt(300_000))
        self.assertEqual(prompt(310_000), "")
        answer = self.hook("PostToolUse", self.root, tool_name="Bash", tool_input={},
                           transcript_path=self.transcript(310_000), context_window={"context_window_size": 400_000})
        self.assertIn("Hand off now", self.context(answer))

    def test_stop_is_silent(self):
        self.hook("UserPromptSubmit", self.root, prompt="x")
        self.assertIsNone(self.hook("Stop", self.root, transcript_path=self.transcript(390_000),
                                    context_window={"context_window_size": 400_000}))
        self.assertEqual(registry.get(self.root, "session-s1")["context_share"], 0.975)

    def test_git_hook(self):
        import shutil
        shutil.copytree(HARNESS, self.root / "harness", ignore=shutil.ignore_patterns("__pycache__", "web"))
        self.write(self.root, ".gitignore", "__pycache__/\n")
        self.ok(self.root, "render")
        self.ok(self.root, "install-git-hook")
        git(self.root, "add", "-A")
        git(self.root, "commit", "--quiet", "-m", "harness")
        self.write(self.root, "stray.md", "x")
        git(self.root, "add", "-A")
        with self.assertRaises(subprocess.CalledProcessError) as caught:
            git(self.root, "commit", "--quiet", "-m", "stray")
        self.assertIn("stray Markdown file", caught.exception.stderr + caught.exception.stdout)


if __name__ == "__main__":
    unittest.main()
