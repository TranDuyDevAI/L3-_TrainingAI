"""Offline checks for the bounded model/host exchange."""
import json
import unittest
from unittest.mock import Mock, patch

from cycle import run
from host import NAME

BAD = json.dumps({"name": NAME, "arguments": {"split": "val"}})
GOOD = json.dumps({"name": NAME, "arguments": {"split": "validation"}})
ANSWER = dict(split="validation", images=9, global_patient_overlap=0)


class Cycle(unittest.TestCase):
    @patch("host.audit", return_value=dict(validation=9, patient_overlap=0))
    def test_observations(self, audit):
        seen = []

        def model(messages, schema):
            seen.append(json.dumps(messages))
            return GOOD if len(seen) == 1 else json.dumps(ANSWER)

        result = run(BAD, model)
        self.assertEqual(result["status"], "matched")
        self.assertIn("INVALID_ARGUMENTS", seen[0])
        self.assertIn("global_patient_overlap", seen[1])
        audit.assert_called_once_with()

    @patch("host.audit")
    def test_bounded(self, audit):
        model = Mock(return_value=BAD)
        result = run(model=model)
        self.assertEqual(result["status"], "stopped")
        self.assertEqual(model.call_count, 2)
        audit.assert_not_called()

    @patch("host.audit", side_effect=OSError())
    def test_no_retry_audit_failure(self, audit):
        model = Mock(return_value=GOOD)
        self.assertEqual(run(model=model)["status"], "stopped")
        audit.assert_called_once_with()
        self.assertEqual(model.call_count, 1)

    @patch("host.audit", return_value=dict(validation=9, patient_overlap=0))
    def test_model_cannot_override_count(self, audit):
        for text in ("{}", "broken", json.dumps(dict(ANSWER, images=91)),
                     json.dumps(dict(ANSWER, global_patient_overlap=False))):
            with self.subTest(text=text):
                result = run(model=Mock(side_effect=[GOOD, text]))
                self.assertEqual(result["status"], "model_answer_rejected")
                self.assertEqual(result["verified_answer"], ANSWER)
                self.assertIsNone(result["model_answer"])

    @patch("host.audit", return_value=dict(train=10, patient_overlap=0))
    def test_valid_but_wrong_split(self, audit):
        model = Mock(return_value=GOOD.replace("validation", "train"))
        self.assertEqual(run(model=model)["status"], "wrong_split")
        self.assertEqual(model.call_count, 1)
