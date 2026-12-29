import json
import unittest
from resume import HERE, restore


def load(name):
    return json.loads((HERE / (name + ".json")).read_text())


class Resume(unittest.TestCase):
    def test_continuity(self):
        first = load("first_checkpoint")
        s = restore(first)
        log = load("resume")
        end = log["state"]
        self.assertNotEqual(first["pid"], log["pid"])
        self.assertEqual(s["events"], load("start")["state"]["events"])
        self.assertEqual(s["events"], end["events"][:s["turns"]])
        self.assertEqual(log["resumed_from"]["tokens"], s["tokens"])
        self.assertEqual(end["tokens"], sum(sum(e["usage"]) for e in end["events"]))
        self.assertGreaterEqual(end["elapsed"], s["elapsed"])
        self.assertEqual(sorted(e["action"] for e in end["events"]), ["finish","summary","trials"])
        self.assertEqual(end["reason"], "verified")
        self.assertEqual(end, load("checkpoint")["state"])

    def test_corruption(self):
        for key, value in [("tokens",0), ("turns",0), ("facts",{}), ("goal","other")]:
            record = load("first_checkpoint")
            record["state"][key] = value
            with self.assertRaises(ValueError):
                restore(record)

    def test_changed_source(self):
        record = load("first_checkpoint")
        record["source"]["trials"] = []
        with self.assertRaises(ValueError):
            restore(record)

    def test_finished(self):
        with self.assertRaises(ValueError):
            restore(load("checkpoint"))
