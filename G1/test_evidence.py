"""Replay the submitted examples and local model responses without Ollama."""
import csv
import json
import re
import shlex
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET

import p03
from guard import checked

ROOT = Path(__file__).resolve().parents[1]


class Evidence(unittest.TestCase):
    def test_p01(self):
        doc = (ROOT / "README.md").read_text(encoding="utf-8").split("## P01\n")[1]
        example = ET.fromstring(doc.split("```xml")[1].split("```")[0])
        pairs = [(example.findtext("data"), doc.split("```json")[1].split("```")[0])]
        pairs.extend(re.findall(r'\| `(\{.*?\})` \| `(\{.*?\})` \|', doc))
        self.assertEqual(len(pairs), 5)
        for audit, answer in pairs:
            checked(answer, json.loads(audit))

    def test_p02(self):
        folder = ROOT / "P02" / "xray"
        with (folder / "holdout.csv").open(encoding="utf-8") as stream:
            cases = list(csv.DictReader(stream))
        lines = (folder / "ollama_results.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(len(cases), 16)
        scores = [0, 0]
        for case, line in zip(cases, lines[2:-4], strict=True):
            key, gold, v0, v1 = shlex.split(line)
            self.assertEqual((key, gold), (case["id"], case["label"]))
            self.assertEqual(v1, "SPLIT")
            for i, prediction in enumerate((v0, v1)):
                self.assertIn(prediction, {"SPLIT", "MEMORY", "LABEL", "REVIEW"})
                scores[i] += prediction == gold
        self.assertEqual(scores, [4, 4])

    def test_p03(self):
        rows = json.loads(Path(p03.__file__).with_name("p03_results.json").read_text(encoding="utf-8"))["results"]
        cases = [(mode, case) for mode in ("json", "schema") for case in p03.cases()]
        for row, (mode, case) in zip(rows, cases, strict=True):
            self.assertEqual(row, dict(mode=mode, **p03.evaluate(*case, lambda _: row["raw"])))


if __name__ == "__main__":
    unittest.main()
