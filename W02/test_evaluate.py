import json
from pathlib import Path
from unittest import TestCase
from W01.router import route


class Replay(TestCase):
    def test_report(self):
        report = json.loads(Path(__file__).with_name("results.json").read_text())
        for mode, count in [("single",1),("dual",2)]:
            rows = report[mode]["rows"]
            self.assertEqual(len(rows),10)
            for row in rows:
                self.assertEqual(len(row["votes"]),count)
                self.assertEqual(route(row["case"]["log"], row["votes"]), row["result"])
                self.assertEqual(row["correct"], row["result"]["route"] == row["case"]["label"]
                                 and all("error" not in v for v in row["votes"]))
            for k in ("correct","tokens","ms"):
                self.assertEqual(sum(r[k] for r in rows),report[mode]["summary"][k])

    def test_disagreement(self):
        votes = [dict(label=k,evidence_verified=True) for k in ("LABEL","MEMORY")]
        self.assertEqual(route("CUDA",votes)["route"], "ESCALATE")
