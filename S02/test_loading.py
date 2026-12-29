import json
from tempfile import TemporaryDirectory
from pathlib import Path
import unittest
from unittest.mock import patch
import demo
from loader import DOC, SKILL, discover, instructions


class Loading(unittest.TestCase):
    def test_byte_boundary(self):
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "SKILL.md"
            header = f"---\r\nname: {path.parent.name}\r\ndescription: demo\r\n---\r\n".encode()
            path.write_bytes(header + b"\xff")
            _, offset = discover(path)
            self.assertEqual(offset, len(header))
            with self.assertRaises(UnicodeDecodeError):
                instructions(offset, path)

    def test_skip(self):
        with patch("demo.instructions") as read, patch("demo.subprocess.run") as execute:
            self.assertEqual(demo.run("theory", None, lambda *args: "no_match")["decision"], "SKIP")
            read.assert_not_called()
            execute.assert_not_called()

    def test_wait(self):
        with patch("demo.subprocess.run") as execute:
            self.assertEqual(demo.run("review", None, lambda *args: SKILL.name)["decision"], "WAIT")
            execute.assert_not_called()

    def test_unregistered(self):
        with self.assertRaises(ValueError):
            demo.run("review", {}, lambda *args: "../other")

    def test_replay_trace(self):
        report = json.loads(Path(__file__).with_name("trace.json").read_text(encoding="utf8"))
        self.assertEqual(len(report["traces"]), len(demo.CASES))
        self.assertEqual(report["lines"], len(DOC.read_text(encoding="utf8").splitlines()))
        self.assertLess(report["lines"], 500)
        for saved, (question, audit, expected) in zip(report["traces"], demo.CASES):
            replay = demo.run(question, audit, lambda *args: saved["selected"])
            # Git may check out CRLF as LF. Verify byte accounting per checkout.
            for trace in (saved, replay):
                events = trace["events"]
                header = events[0].pop("bytes_read")
                if len(events) > 1:
                    self.assertEqual(events[1].pop("start_byte"), header)
                    body = events[1].pop("bytes_read")
                    if trace is replay:
                        self.assertEqual(header + body, DOC.stat().st_size)
            self.assertEqual(replay, saved)
            self.assertEqual(replay["decision"], expected)
            tiers = {"SKIP": [1], "WAIT": [1, 2]}.get(expected, [1, 2, 3])
            self.assertEqual([e["tier"] for e in replay["events"]], tiers)
            if len(tiers) == 3:
                self.assertEqual(replay["events"][-1]["output"]["issues"],
                                 ["SPLIT"] if expected == "BLOCK" else [])
