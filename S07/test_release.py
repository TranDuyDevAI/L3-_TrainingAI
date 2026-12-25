import json
import subprocess
import sys
import unittest
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / ".agents/skills/xray-preflight"


class Release(unittest.TestCase):
    def test_metadata(self):
        front = (SKILL / "SKILL.md").read_text(encoding="utf8").split("---", 2)[1]
        meta = yaml.safe_load(front)["metadata"]
        self.assertEqual(meta["owner"], "TranDuyDevAI")
        self.assertLess(date.fromisoformat(meta["review-by"]), date.fromisoformat(meta["sunset"]))
        self.assertIn("## " + meta["version"], (ROOT / "S07/CHANGELOG.md").read_text(encoding="utf8"))

    def run_check(self, number):
        data = '{"pretrained":false,"patient_overlap":0,"num_outputs":14,"extra":' + number + '}'
        return subprocess.run([sys.executable, "-B", str(SKILL / "scripts/check.py")],
                              input=data, capture_output=True, text=True, timeout=15)

    def test_overflow(self):
        for number in ("1e999", "-1e999"):
            with self.subTest(number=number):
                result = self.run_check(number)
                self.assertEqual(result.returncode, 2)
                self.assertEqual(result.stdout, "")

    def test_finite(self):
        result = self.run_check("1.25e2")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(json.loads(result.stdout), {"decision": "READY", "issues": []})


if __name__ == "__main__":
    unittest.main()
