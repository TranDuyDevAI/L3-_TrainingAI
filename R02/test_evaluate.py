import json
from pathlib import Path
from unittest import TestCase
from R02.evaluate import evaluate
from R01.pipeline import answer, Index, NOT_FOUND


class EvalTests(TestCase):
    def test_dev_and_holdout_reproducible(self):
        here=Path(__file__).resolve().parent
        for cases,results in [("cases.json","results.json"),("holdout.json","holdout-results.json")]:
            run=evaluate(json.loads((here/cases).read_text(encoding="utf8")))
            expected=json.loads((here/results).read_text(encoding="utf8"))
            self.assertEqual(run,expected)
            s=run["summary"]
            self.assertEqual(s["unsupported_claims"],0)
            self.assertEqual(s["recall_at_3"],1)
            self.assertEqual(s["abstention_unanswerable"],1)

    def test_malicious_generator_rejected(self):
        result=answer("AUTO_320 plateau dừng sau bao nhiêu vòng?",Index(),
            generator=lambda messages,schema:{"quotes":[{"id":"auto:118-118","quote":"Invented statement that training hit 99% AUROC."}]})
        self.assertEqual(result["answer"],NOT_FOUND)
        self.assertTrue(result["abstained"])
