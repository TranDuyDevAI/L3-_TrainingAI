import unittest
from AG06.planner import *


class Planning(unittest.TestCase):
    def test_replan(self):
        r = run(missing_trials)
        self.assertEqual(r["status"], "done")
        self.assertEqual(r["facts"], run()["facts"])
        self.assertEqual([e["step"] for e in r["events"]], ["summary","trials","trials","compare"])
        self.assertEqual(r["plans"][1]["steps"][1]["source"], BACKUP)

    def test_stop(self):
        r = run(lambda _: {})
        self.assertEqual((r["status"], len(r["events"])), ("review", 2))

    def test_conflict(self):
        def load(source):
            data = missing_trials(source)
            if source == BACKUP:
                data["summary"]["best_ap"] = 1
            return data
        self.assertEqual(run(load)["status"], "review")

    def test_rules(self):
        for invalid in [[], [True], [float("nan")], [1.2]]:
            self.assertFalse(check("valid_aps", invalid, {}))
        self.assertFalse(check("matches_evidence", True, read(PRIMARY)))
        self.assertFalse(check("valid_summary", {}, {}))
