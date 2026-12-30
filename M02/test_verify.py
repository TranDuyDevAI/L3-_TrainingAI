import json
import subprocess
import sys
import unittest
from verify import HERE, SOURCE, MEMORY, audit, verify


class ContractTests(unittest.TestCase):
    def setUp(self):
        self.raw = (HERE.parent / SOURCE).read_bytes()
        self.memory = (HERE.parent / MEMORY).read_bytes()

    def test_child_response(self):
        out = subprocess.check_output([sys.executable, "-B", str(HERE / "verify.py")])
        self.assertEqual(out.strip(), b"verified")

    def test_wrong_memory(self):
        changed = dict(json.loads(self.memory), decision="review_candidate")
        result = audit(self.raw, json.dumps(changed).encode())
        self.assertEqual(result["status"], "mismatch")
        self.assertEqual(result["mismatches"], ["decision"])

    def test_tampered_evidence(self):
        reply = audit(self.raw, self.memory)
        reply["evidence"][SOURCE] = "0" * 64
        with self.assertRaises(ValueError):
            verify(reply, self.raw, self.memory)

    def test_invalid_input(self):
        for trials in ([], [False], [1.2], [float("nan")]):
            data = dict(json.loads(self.raw), trials=trials)
            with self.assertRaises(ValueError):
                audit(json.dumps(data).encode(), self.memory)

    def test_blocked(self):
        with self.assertRaises(ValueError):
            verify({"status": "blocked"}, self.raw, self.memory)
