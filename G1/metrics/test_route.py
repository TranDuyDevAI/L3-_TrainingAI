import json
import unittest
from xml.etree import ElementTree as ET
from route import HERE, select, serve


class Routing(unittest.TestCase):
    def setUp(self):
        self.data = json.loads((HERE / "ollama_results.json").read_text(encoding="utf8"))

    def test_selection(self):
        self.assertEqual(select(self.data), {"lookup": True, "compare": True})
        for row in self.data["results"]:
            if row["route"] == "lookup" and row["think"]:
                row["finish"] = "length"
        self.assertEqual(select(self.data), {"lookup": False, "compare": True})

    def test_missing(self):
        self.data["results"].pop()
        with self.assertRaises(ValueError):
            select(self.data)

    def test_live(self):
        lookup, compare = json.loads((HERE / "live.json").read_text())
        for sample, expected in [(lookup, .87), (compare, .08)]:
            def replay(name, route, lines, level):
                self.assertEqual(level, 2)
                return dict(raw=json.dumps(sample["answer"]), tokens=sample["tokens"], finish="stop")
            self.assertEqual(serve(sample["route"], sample["lines"], self.data, replay), sample)
            self.assertEqual(sample["answer"]["value"], expected)
        self.assertNotIn("audit", lookup)
        root = ET.fromstring(compare["audit"])
        self.assertEqual(json.loads(root.findtext("thinking")), compare["lines"])
        self.assertEqual(json.loads(root.findtext("answer")), compare["answer"])
