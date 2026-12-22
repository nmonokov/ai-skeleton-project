"""Reading Claude Code transcripts: counting once, forks, broken files, the cache."""

import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "harness"))
sys.path.insert(0, str(HERE / "fixtures" / "dashboard"))

import stats  # noqa: E402
from demo import transcript_line, usage, write  # noqa: E402

START = datetime(2026, 1, 5, 9, 0, tzinfo=timezone.utc)
PROJECT = "/work/my.app"
FOLDER = "-work-my-app"


def at(minutes):
    return START + timedelta(minutes=minutes)


class StatsTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.home = Path(temporary.name)

    def collect(self):
        return stats.collect([PROJECT], self.home)

    def session(self, name, *lines, folder=FOLDER):
        write(self.home / folder / f"{name}.jsonl", "".join(lines))

    def agent(self, session, name, *lines, meta=None, folder=FOLDER):
        base = self.home / folder / session / "subagents"
        write(base / f"agent-{name}.jsonl", "".join(lines))
        if meta is not None:
            write(base / f"agent-{name}.meta.json", meta if isinstance(meta, str) else json.dumps(meta))

    def test_folder_names(self):
        self.assertEqual(stats.folder_names("C:\\Dev\\my.app"), {"C--Dev-my-app"})
        self.assertIn("-work-my-app", stats.folder_names("/work/my_app"))

    def test_one_message_on_several_lines_counts_once(self):
        self.session("one", transcript_line(at(0), "one"), transcript_line(at(1), "one", "m1", usage(5)),
                     transcript_line(at(2), "one", "m1", usage(120)), transcript_line(at(3), "one", "m2", usage(30)))
        found = self.collect()["sessions"][0]
        self.assertEqual(found["tokens"], {"input": 40, "cache_write": 8000, "cache_read": 180000, "output": 150})
        self.assertEqual(found["seconds"], 180)

    def test_agents_by_type_in_all_worktrees(self):
        tree = FOLDER + "--claude-worktrees-brave-fox"
        self.session("one", transcript_line(at(0), "one", "m1", usage(10)))
        self.session("two", transcript_line(at(0), "two", "m2", usage(10)), folder=tree)
        self.session("other", transcript_line(at(0), "other", "m9", usage(999)), folder=FOLDER + "-two")
        self.agent("one", "a", transcript_line(at(1), "one", "a1", usage(100)),
                   transcript_line(at(5), "one", "a2", usage(100)), meta={"agentType": "developer"})
        self.agent("two", "b", transcript_line(at(1), "two", "b1", usage(50)),
                   transcript_line(at(3), "two", "b2", usage(50)), meta={"agentType": "developer"}, folder=tree)
        self.agent("two", "c", transcript_line(at(4), "two", "c1", usage(7)), folder=tree)
        found = self.collect()
        rows = {row["type"]: row for row in found["agents"]}
        developer = rows["developer"]
        self.assertEqual((developer["runs"], developer["tokens"]["output"], developer["seconds"]), (2, 300, 360))
        self.assertEqual(rows["unknown"]["runs"], 1)
        self.assertEqual(found["totals"]["tokens"]["output"], 327)

    def test_long_pauses_are_not_work(self):
        self.session("one", *(transcript_line(at(minutes), "one") for minutes in (0, 10, 300, 305)))
        self.assertEqual(self.collect()["sessions"][0]["seconds"], 15 * 60)

    def test_a_fork_counts_only_what_is_new(self):
        shared = [transcript_line(at(0), "one", "m1", usage(100)), transcript_line(at(5), "one", "m2", usage(100))]
        self.session("one", *shared, transcript_line(at(8), "one", "m3", usage(1)))
        self.session("two", *shared, transcript_line(at(60), "two", "m4", usage(10)),
                     transcript_line(at(62), "two", "m5", usage(10)))
        run = transcript_line(at(2), "one", "a1", usage(40))
        self.agent("one", "a", run, meta={"agentType": "scout"})
        self.agent("two", "a", run, meta={"stoppedForCopy": True})
        found = self.collect()
        self.assertEqual(found["totals"]["tokens"]["output"], 261)
        self.assertEqual([(row["type"], row["runs"]) for row in found["agents"]], [("scout", 1)])
        sessions = {session["id"]: session for session in found["sessions"]}
        self.assertEqual(sessions["one"]["tokens"]["output"], 201)
        self.assertEqual((sessions["two"]["tokens"]["output"], sessions["two"]["seconds"]), (20, 120))

    def test_broken_transcripts_give_no_data(self):
        good = transcript_line(at(0), "one", "m1", usage(10))
        self.session("one", good, "{broken\n", "[1, 2]\n", "null\n", "\n", '{"type": "assistant", "message": 5}\n',
                     '{"type": "assistant", "message": {"id": 7, "usage": "many"}, "timestamp": 12}\n', good[:40])
        self.session("empty")
        write(self.home / FOLDER / "bytes.jsonl", "\0\ufffd" * 50)
        strange = {"input_tokens": "3", "output_tokens": None, "cache_read_input_tokens": -1}
        self.agent("one", "a", transcript_line(at(0), "one", "a1", strange), meta="{broken")
        self.agent("one", "b", meta=[1])
        found = self.collect()
        sessions = {session["id"]: session for session in found["sessions"]}
        self.assertEqual(sessions["one"]["tokens"]["output"], 10)
        self.assertEqual((sessions["empty"]["tokens"]["output"], sessions["empty"]["seconds"]), (None, None))
        self.assertEqual(found["agents"][0]["runs"], 2)
        self.assertIsNone(found["agents"][0]["tokens"]["output"])
        json.dumps(found)

    def test_an_unreadable_file_hides_only_itself(self):
        self.session("one", transcript_line(at(0), "one", "m1", usage(10)))
        self.session("two", transcript_line(at(0), "two", "m2", usage(10)))
        parse = stats._parse_transcript

        def fail_on_two(path):
            if path.stem == "two":
                raise KeyError("a new format")
            return parse(path)
        with mock.patch.object(stats, "_parse_transcript", fail_on_two):
            found = self.collect()
        self.assertEqual((found["unreadable"], [s["id"] for s in found["sessions"]]), (1, ["one"]))

    def test_no_transcripts(self):
        self.assertFalse(self.collect()["available"])
        self.assertFalse(stats.collect([PROJECT], self.home / "missing")["available"])

    def test_a_file_is_parsed_again_only_when_it_changes(self):
        self.session("one", transcript_line(at(0), "one", "m1", usage(10)))
        with mock.patch.object(stats, "_parse_transcript", wraps=stats._parse_transcript) as parse:
            self.collect()
            self.collect()
            self.assertEqual(parse.call_count, 1)
            self.session("one", transcript_line(at(0), "one", "m1", usage(10)),
                         transcript_line(at(1), "one", "m2", usage(5)))
            self.assertEqual(self.collect()["totals"]["tokens"]["output"], 15)
            self.assertEqual(parse.call_count, 2)


class HomeTest(unittest.TestCase):
    def test_config_folder_can_be_moved(self):
        with mock.patch.dict(os.environ, {"CLAUDE_CONFIG_DIR": "elsewhere"}):
            self.assertEqual(stats.transcripts_home(), Path("elsewhere") / "projects")


if __name__ == "__main__":
    unittest.main()
