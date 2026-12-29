import unittest
from unittest.mock import patch
from W01 import router as r


class Gate(unittest.TestCase):
    def test_reject_input(self):
        for text in ("", "x"*257, "a\nb", None):
            with self.assertRaises(ValueError):
                r.classify(text,"qwen3:4b")

    def test_routes(self):
        vote = dict(evidence_verified=True,label="MEMORY")
        for text, expected in [("CUDA failure","MEMORY"), ("CUDA label","ESCALATE"),
                               ("unknown","ESCALATE")]:
            self.assertEqual(r.route(text,[vote])["route"],expected)
        self.assertEqual(r.route("CUDA",[{}])["reason"],"invalid_stage")

    @patch("W01.router.request")
    def test_quote(self, request):
        m = "qwen3:4b"
        request.side_effect = [dict(models=[dict(name=m,digest=r.PINS[m])]),
            dict(done_reason="stop",prompt_eval_count=10,eval_count=5,
                 response='{"evidence":"wrong","label":"MEMORY"}')]
        self.assertEqual(r.classify("CUDA",m)["error"],"invalid_stage")
        self.assertEqual(request.call_count,2)

    @patch("W01.router.time.sleep")
    @patch("W01.router.request",side_effect=TimeoutError)
    def test_retry(self, request, sleep):
        self.assertEqual(r.classify("CUDA","qwen3:4b")["error"],"unavailable")
        self.assertEqual(request.call_count,4)
        self.assertEqual(sleep.call_count,3)
