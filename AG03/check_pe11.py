import json
import unittest
from pathlib import Path
from AG03.pe11 import audit, MODELS


class StrictToolChoice(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = audit()

    def test_matrix(self):
        requests = self.report["requests"]
        self.assertEqual(len(requests), 4)
        for model in MODELS:
            rows = [r for r in requests if r["model"] == model]
            self.assertCountEqual([r["tool_choice"] for r in rows], [{"type":"auto"}, {"type":"none"}])
            for r in rows:
                self.assertEqual(len(r["tools"]), 2)
                for t in r["tools"]:
                    self.assertIs(t["strict"], True)
                    self.assertIs(t["input_schema"]["additionalProperties"], False)

    def test_invalid_blocked(self):
        for model in MODELS:
            self.assertCountEqual([r["case"] for r in self.report["blocked_before_send"]
                                   if r["model"] == model],
                                  ["any", "tool", "strict_false", "strict_missing", "override"])

    def test_trace(self):
        self.assertEqual(self.report, json.loads(Path(__file__).with_name("pe11.json").read_bytes()))
        self.assertNotIn("offline-placeholder", json.dumps(self.report))


if __name__ == "__main__":
    unittest.main()
