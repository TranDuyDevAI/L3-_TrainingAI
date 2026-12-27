import json
import unittest
from unittest.mock import patch

from host import NAME, TOOL, dispatch


def request(split):
    return json.dumps({"name": NAME, "arguments": {"split": split}})


class HostTests(unittest.TestCase):
    @patch("host.audit")
    def test_valid(self, audit):
        audit.return_value = dict(train=9, validation=3, test=4, patient_overlap=1)
        for split in ("train", "validation", "test"):
            with self.subTest(split=split):
                self.assertEqual(dispatch(request(split)), {"is_error": False, "result": {
                    "split": split, "images": audit.return_value[split], "global_patient_overlap": 1}})
        self.assertEqual(audit.call_count, 3)

    @patch("host.audit")
    def test_reject_before_execution(self, audit):
        cases = [request(x) for x in ("val", "../data", "TRAIN", "", 0, True, None, [], {})]
        cases += [None, "{", "[]", "{}", " "*2049, request("train") + "{}",
                  '{"name":"get_split_summary","arguments":{"split":"train","split":"test"}}',
                  '{"name":"launch_training","arguments":{"split":"train"}}',
                  '{"name":"get_split_summary","arguments":{}}',
                  '{"name":"get_split_summary","arguments":{"split":"test","path":"data"}}',
                  '{"name":"get_split_summary","arguments":{"split":"train"},"run":true}']
        for raw in cases:
            with self.subTest(raw=str(raw)[:80]):
                result = dispatch(raw)
                self.assertIs(result["is_error"], True)
                self.assertTrue(result["error"]["reason"])
                self.assertNotIn("result", result)
        audit.assert_not_called()

    @patch("host.audit", side_effect=FileNotFoundError("PRIVATE_PATH"))
    def test_io_error(self, audit):
        result = dispatch(request("train"))
        self.assertEqual(result["error"]["code"], "AUDIT_FAILED")
        self.assertNotIn("PRIVATE_PATH", str(result))

    @patch("host.audit")
    def test_bad_stats(self, audit):
        for count in (-1, True, "5", None):
            audit.return_value = dict(train=count, patient_overlap=0)
            self.assertTrue(dispatch(request("train"))["is_error"])

    @patch("host.audit")
    def test_repair(self, audit):
        audit.return_value = dict(validation=8824, patient_overlap=0)
        bad = dispatch(request("val"))
        self.assertIn("validation", bad["error"]["reason"])
        audit.assert_not_called()
        self.assertFalse(dispatch(request("validation"))["is_error"])
        audit.assert_called_once_with()

    def test_tool_contract(self):
        self.assertEqual(TOOL["function"]["name"], NAME)
        self.assertTrue(TOOL["function"]["description"])
        self.assertFalse(TOOL["function"]["parameters"]["additionalProperties"])
