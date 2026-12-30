import json
import unittest
import uuid
from observe import CASES, HERE, LIVE, observe


class TraceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = json.loads((HERE / "traces.json").read_bytes())

    def test_coverage(self):
        self.assertCountEqual([r["case"] for r in self.rows], CASES.keys())
        ids = {uuid.UUID(hex=r["trace_id"]) for r in self.rows}
        self.assertEqual(len(ids), len(CASES))
        for row in self.rows:
            reason, reads = CASES[row["case"]]
            self.assertEqual(row["stop_reason"], reason)
            self.assertTrue(row["passed"])
            self.assertEqual(sum(t["tool"] is not None for t in row["turns"]), reads)

    def test_accounting(self):
        for row in self.rows:
            turns = row["turns"]
            self.assertTrue(turns)
            self.assertGreaterEqual(row["total_ms"] + 0.001, sum(t["call_ms"] for t in turns))
            for i, t in enumerate(turns, 1):
                self.assertEqual(i, t["turn"])
                self.assertGreaterEqual(t["call_ms"], 0)
                self.assertEqual(t["tool"] is not None, t["stop_reason"] == "tool_use")
            if row["case"] in ("timeout", "no_usage"):
                self.assertIsNone(row["tokens"])
            else:
                self.assertEqual(row["tokens"], sum(t["input_tokens"] + t["output_tokens"]
                                                   for t in turns))

    def test_live(self):
        for row in self.rows:
            if row["case"] in LIVE:
                self.assertEqual(row["source"], "ollama")
                self.assertGreater(row["tokens"], 0)
                if row["case"] == "normal":
                    self.assertCountEqual([t["tool"] for t in row["turns"] if t["tool"]],
                                          ["summary", "trials"])
                    self.assertEqual(row["turns"][-1]["action"], "finish")
                else:
                    self.assertEqual(len(row["turns"]), 1)

    def test_failure_replay(self):
        for case in CASES.keys() - LIVE:
            with self.subTest(case=case):
                row = observe(case)
                self.assertTrue(row["passed"])
                last = row["turns"][-1]
                self.assertIsNone(last["tool"])
                self.assertEqual(last["stop_reason"], CASES[case][0])
