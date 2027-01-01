from unittest import TestCase
from W04.audit import audit,load_rows
from W04.rehearsal import drill
from tempfile import TemporaryDirectory
from pathlib import Path

class OperationalTests(TestCase):
    def test_rehearsal(self):
        result=drill()
        self.assertTrue(all(result["checks"].values()))
        self.assertEqual(result["historical_ollama_report"]["measured_tokens"],385)
        self.assertEqual(result["historical_ollama_report"]["p95_ms"],926)
    def test_cost_and_admission(self):
        rows=[dict(trace="a",backend="ollama",usage_complete=True,tokens=700,ms=10000,status="done"),
              dict(trace="b",backend="ollama",usage_complete=False,tokens=0,ms=20000,status="failed"),
              dict(trace="c",backend="reference",usage_complete=True,tokens=0,ms=1,status="disabled")]
        report=audit(rows)
        self.assertEqual(report["admitted"],2)
        self.assertEqual(report["ollama_unknown_usage_runs"],1)
        self.assertEqual(report["measured_tokens"],700)
        self.assertIsNone(report["cost"])
        self.assertEqual(set(report["alerts"]),{"latency_slo","token_budget","valid_response_slo","unknown_usage"})
        cost=audit(rows,100,3000)["cost"]
        self.assertEqual(cost["status"],"estimate_not_metered")
        self.assertAlmostEqual(cost["amount"],2.5)
        with self.assertRaises(ValueError): audit(rows,100)
        with self.assertRaises(ValueError): audit(rows,-100,3000)
    def test_no_trace_db_creation(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"notyet.sqlite"
            with self.assertRaises(FileNotFoundError): load_rows(p)
            self.assertFalse(p.exists())
