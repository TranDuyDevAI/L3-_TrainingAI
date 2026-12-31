import hashlib
import json
import unittest
import audit


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.log = json.loads((audit.HERE / "audit.json").read_bytes())
        self.raw = audit.SOURCE.read_bytes()
        self.worker = self.log["worker"]

    def test_live_record(self):
        self.assertEqual(hashlib.sha256(self.raw).hexdigest(), self.log["sha256"])
        self.assertNotEqual(self.worker["pid"], self.log["host_pid"])
        self.assertEqual(audit.verify(self.worker, self.raw), self.log["verified_counts"])
        self.assertEqual(sum(self.log["verified_counts"].values()), 24)
        counts = [r["input_tokens"] for r in self.worker["findings"].values()]
        self.assertEqual(sum(counts), self.log["input_tokens"])
        self.assertTrue(all(0 < n < 4096 - 96 for n in counts))
        self.assertNotIn("events", json.dumps(self.worker))

    def test_wrong_reason(self):
        self.worker["findings"]["baseline"]["answer"]["reasons"][0] = "deadline"
        with self.assertRaises(ValueError):
            audit.verify(self.worker, self.raw)

    def test_missing_group(self):
        del self.worker["findings"]["limited"]
        with self.assertRaises(ValueError):
            audit.verify(self.worker, self.raw)
