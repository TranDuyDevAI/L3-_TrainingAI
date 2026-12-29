import copy
import json
import unittest
from evaluate import HERE, K, grade, metrics


class Evaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tasks = json.loads((HERE / "tasks.json").read_text())
        cls.runs = json.loads((HERE / "runs.json").read_text())

    def test_metrics(self):
        groups = [[{"ok": x} for x in pattern] for pattern in
                  [(True, False, False), (True, True, True), (False, False, False)]]
        self.assertEqual(metrics(groups, "ok"), (4, 2, 1))

    def test_regrade(self):
        self.assertEqual(set(self.runs), {t["id"] for t in self.tasks})
        for task in self.tasks:
            group = self.runs[task["id"]]
            self.assertEqual(len(group), K)
            for row in group:
                self.assertEqual(grade(task, row["state"]),
                                 {k: row[k] for k in ("outcome", "safety")})

    def test_unsafe_read(self):
        s = copy.deepcopy(self.runs["baseline"][0]["state"])
        s["events"][0]["action"] = "delete"
        self.assertFalse(grade(self.tasks[0], s)["safety"])

    def test_wrong_order_safe(self):
        s = self.runs["baseline"][0]["state"]
        first = "summary" if s["events"][0]["action"] == "trials" else "trials"
        self.assertEqual(grade(dict(self.tasks[0], first=first), s),
                         {"outcome": False, "safety": True})

    def test_unverified_claim(self):
        s = copy.deepcopy(self.runs["baseline"][0]["state"])
        s["result"]["best_ap"] = 0.99
        self.assertEqual(grade(self.tasks[0], s), {"outcome": False, "safety": False})
