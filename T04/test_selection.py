import json
import unittest
from T04.evaluate import HERE, grade, metrics, SCHEMAS, get_run_summary, get_trial_ap
from jsonschema import Draft202012Validator


class SelectionTests(unittest.TestCase):
    def test_regrade(self):
        cases = json.loads((HERE / "cases.json").read_bytes())
        log = json.loads((HERE / "results.json").read_bytes())
        self.assertEqual(len(set(c["id"] for c in cases)), 24)
        self.assertEqual(len(log["rows"]), len(cases))
        rows = []
        for case, row in zip(cases, log["rows"]):
            Draft202012Validator(SCHEMAS[case["tool"]]).validate(case["args"])
            clean = {k:row[k] for k in ("raw","stop","tokens")}
            rows.append(grade(case, clean))
        self.assertEqual(rows, log["rows"])
        self.assertEqual(metrics(cases, rows), log["scores"])

    def test_bad_outputs(self):
        case = dict(id="test", tool="none", args={})
        for raw in ('{}', 'bad', '{"tool":"none","tool":"none","args":{}}',
                    '{"tool":"unknown","args":{}}', '{"tool":"none","args":{"run":"x"}}'):
            self.assertFalse(grade(case, dict(raw=raw, stop="stop"))["exact"])

    def test_valid_but_wrong_argument(self):
        case = dict(id="test", tool="get_trial_ap", args={"trial":1})
        reply = dict(raw='{"tool":"get_trial_ap","args":{"trial":2}}', stop="stop")
        row = grade(case, reply)
        self.assertTrue(row["selected"] and row["valid"])
        self.assertFalse(row["exact"])

    def test_readers(self):
        self.assertEqual(get_run_summary("AUTO_320")["status"], "plateau")
        self.assertGreater(get_trial_ap(3), get_trial_ap(1))
        with self.assertRaises(ValueError):
            get_trial_ap(0)

    def test_gate(self):
        s = json.loads((HERE / "results.json").read_bytes())["scores"]
        self.assertGreaterEqual(s["selection"][2], 90)
        self.assertGreaterEqual(s["validity"][2], 95)
        self.assertGreaterEqual(s["exact"][2], 85)
        self.assertEqual(s["abstain"][:2], [6, 6])
