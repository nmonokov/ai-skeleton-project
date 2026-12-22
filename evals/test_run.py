"""python -m unittest discover -s evals: the runner with a stand-in for Claude, no tokens."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import run

SKILL = {"id": "stop-slop", "kind": "skill", "path": "skills/stop-slop", "requires": []}


def tool_use(name, **values):
    return {"type": "assistant", "message": {"content": [{"type": "tool_use", "name": name, "input": values}]}}


class Verdict(unittest.TestCase):
    def test_same_results_are_no_difference(self):
        self.assertEqual(run.verdict([0] * 6, [0] * 6, ["tie"] * 6), "no difference")

    def test_steady_gain_helps(self):
        self.assertEqual(run.verdict([15, 20, 10, 15, 25, 10], [0] * 6, ["tie"] * 6), "helps")

    def test_judge_alone_can_decide(self):
        self.assertEqual(run.verdict([0] * 6, [0] * 6, ["with"] * 5 + ["tie"]), "helps")

    def test_steady_loss_hurts(self):
        self.assertEqual(run.verdict([-15, -20, -10, -15, -25, -10], [0] * 6, ["tie"] * 6), "hurts")

    def test_four_pairs_never_prove_anything(self):
        self.assertEqual(run.verdict([40] * 4, [0] * 4, ["with"] * 4), "too few pairs for a verdict")

    def test_better_craft_that_breaks_the_task_is_no_help(self):
        self.assertNotEqual(run.verdict([15] * 6, [-5] * 6, ["with"] * 6), "helps")

    def test_chance_of_six_equal_signs(self):
        self.assertAlmostEqual(run.chance([1] * 6), 2 / 64)


class Judge(unittest.TestCase):
    def test_a_winner_must_survive_the_swap(self):
        self.assertEqual(run.pair_winner([{"winner": "with"}, {"winner": "with"}]), "with")
        self.assertEqual(run.pair_winner([{"winner": "with"}, {"winner": "without"}]), "tie")
        self.assertEqual(run.pair_winner([{"winner": "with"}, {"winner": "tie"}]), "tie")

    def test_the_answer_is_mapped_back_from_the_random_order(self):
        pair = {"part": SKILL, "case": "react-best-practices/orders-page", "with": {"diff": "made with stop-slop"},
                "without": {"diff": "plain"}}
        for swapped, winner in ((False, "with"), (True, "without")):
            with tempfile.TemporaryDirectory() as folder, mock.patch.object(run, "call_claude") as call:
                call.return_value = ([{"type": "result", "is_error": False, "structured_output": {
                    "winner": "A", "score_a": 8, "score_b": 5, "reasoning": ""}}], "", 1)
                answer = run.judge_once(pair, swapped, Path(folder), "m", "low")
            self.assertEqual((answer["winner"], answer[f"score_{winner}"]), (winner, 8))
            self.assertNotIn("stop-slop", call.call_args.args[1])


class Isolation(unittest.TestCase):
    def test_work_folder_below_a_claude_folder_is_refused(self):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / ".claude").mkdir()
            with self.assertRaises(SystemExit):
                run.require_clean_parents(Path(folder) / "deep" / "work")

    def test_variables_of_the_calling_session_do_not_reach_the_run(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CODE_SESSION_ID": "x", "ANTHROPIC_BASE_URL": "y"}):
            kept = run.clean_environment(Path("somewhere"))
        self.assertFalse({"CLAUDE_CODE_SESSION_ID", "ANTHROPIC_BASE_URL"} & set(kept))

    def test_opened_and_outside_are_seen_in_the_transcript(self):
        project = Path("C:/work/runs/1/project") if os.name == "nt" else Path("/work/runs/1/project")
        events = [tool_use("Skill", skill="stop-slop"),
                  tool_use("Bash", command="cd .claude/skills/stop-slop/references && cat phrases.md"),
                  tool_use("Write", file_path=f"{project}/a.mjs", content="fetch('http://localhost/x')"),
                  tool_use("Read", file_path="../../2/project/x.js")]
        opened, read, outside = run.look_into(events, SKILL, project)
        self.assertTrue(opened)
        self.assertEqual(read, ["phrases.md"])
        self.assertEqual(outside, ["Read ../../2/project/x.js"])

    def test_a_set_of_rules_is_installed_whole_and_hidden_from_the_judge(self):
        part = run.catalog_parts()["code-rules"]
        with tempfile.TemporaryDirectory() as folder:
            run.install_part(part, Path(folder))
            found = {path.stem for path in (Path(folder) / ".claude" / "rules").iterdir()}
        self.assertEqual(found, set(run.SETS["code-rules"]))
        self.assertEqual(run.without_names("`testing`, performance.md, coding-style", part), "`[...]`, [...].md, [...]")
        self.assertEqual(run.without_names("performance.now() in testing", part), "performance.now() in testing")

    def test_rules_noted_at_the_same_time_are_all_kept(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(run.__file__).parent / "lib" / "note_stdin.py"
            command = [sys.executable, str(script), str(Path(folder) / "loaded.jsonl")]
            hooks = [subprocess.Popen(command, stdin=subprocess.PIPE, text=True) for _ in range(8)]
            for number, hook in enumerate(hooks):
                hook.stdin.write(json.dumps({"file_path": str(Path(folder) / f"{number}.md")}))
            for hook in hooks:
                hook.communicate()
            self.assertEqual(len(run.loaded_instructions(Path(folder), folder)), 8)

    def test_the_first_request_holds_what_is_read_before_the_work(self):
        usage = {"input_tokens": 3, "cache_creation_input_tokens": 400, "cache_read_input_tokens": 5000}
        events = [{"type": "system"}, {"type": "assistant", "message": {"usage": usage}},
                  {"type": "assistant", "message": {"usage": {"input_tokens": 9}}}]
        self.assertEqual(run.first_request(events), 5403)
        self.assertEqual(run.first_request([]), 0)

    def test_the_home_folder_does_not_reach_the_results(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(run, "RESULTS", Path(folder)):
            run.save_results("x", {"runs": [str(Path.home() / "a"), (Path.home() / "b").as_posix()], "judgements": []})
            text = run.results_file("x").read_text(encoding="utf-8")
        self.assertNotIn(Path.home().name, text)
        self.assertEqual(text.count("~"), 2)

    def test_both_sides_of_an_agent_test_differ_only_in_the_role_text(self):
        part = run.catalog_parts()["reviewer"]
        plain, role = (json.loads(run.role_options(part, side)[1])[run.ROLE] for side in (False, True))
        self.assertNotEqual(plain.pop("prompt"), role.pop("prompt"))
        self.assertEqual(plain, role)


if __name__ == "__main__":
    unittest.main()
