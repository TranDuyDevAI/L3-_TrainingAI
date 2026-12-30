import unittest
from unittest.mock import patch
import evaluate as ev


class ContextTests(unittest.TestCase):
    def test_stop_without_history_or_trials(self):
        with patch.object(ev, "history", side_effect=AssertionError):
            data = {"summary": {"status": "budget"}}
            self.assertEqual(ev.context("stop", data), {"current": {"status": "budget"}})

    def test_compare_no_stale_fields(self):
        with patch.object(ev, "history", side_effect=AssertionError):
            data = {"summary": {"best_ap": 0.4, "old": "ignore"}, "trials": [0.5]}
            self.assertEqual(ev.context("compare", data),
                             {"current": {"best_ap": 0.4, "trials": [0.5]}})

    def test_mismatch_blocks_decision(self):
        def wrong(step, inputs):
            return {"answer": "plateau" if "prior_events" in inputs else "failed"}
        with self.assertRaisesRegex(ValueError, "Answer mismatch"):
            ev.evaluate(ev.read(ev.SOURCE), wrong)

    def test_changed_data(self):
        data = ev.read(ev.SOURCE)
        data["trials"] = [0.6]
        def reply(step, inputs):
            return dict(answer="plateau" if step == "stop" else "yes", input_tokens=50)
        self.assertEqual(ev.evaluate(data, reply)[1]["decision"], "review_candidate")

    def test_live_measurement(self):
        report = ev.read("A05/tokens.json")
        def replay(step, inputs):
            mode = "before" if "prior_events" in inputs else "after"
            row = report["steps"][step][mode]
            self.assertEqual(ev.json.loads(row["prompt"].split("\n", 1)[1]), inputs)
            self.assertGreater(row["input_tokens"], 0)
            return row
        rebuilt, memory = ev.evaluate(ev.read(ev.SOURCE), replay)
        self.assertEqual(rebuilt, report)
        self.assertEqual(memory, ev.read("A05/memory.json"))
        for pair in report["steps"].values():
            self.assertLess(pair["after"]["input_tokens"], pair["before"]["input_tokens"])
