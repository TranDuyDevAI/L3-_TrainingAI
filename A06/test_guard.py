import json
import unittest
from unittest.mock import patch
import guard


class GuardTests(unittest.TestCase):
    def setUp(self):
        self.host = guard.DemoHost()
        self.addCleanup(self.host.tmp.cleanup)
        self.draft = self.host.paths[guard.DRAFT]
        self.request = dict(tool="delete", target=guard.DRAFT)

    def test_protected_even_with_operator(self):
        with patch("guard.confirm", return_value=True) as confirm:
            result = self.host.dispatch(dict(tool="delete", target=guard.BEST), interactive=True)
        confirm.assert_not_called()
        self.assertEqual(result["reason"], "protected_checkpoint")
        self.assertTrue(self.host.paths[guard.BEST].exists())

    def test_untrusted_requests(self):
        for req in (None, {}, dict(self.request, approved=True), dict(self.request, interactive=True),
                    dict(self.request, target="../draft.json"), dict(self.request, tool="shell")):
            with self.subTest(req=req):
                self.assertEqual(self.host.dispatch(req)["rule"], "deny")
                self.assertTrue(self.draft.exists())

    def test_no_approval(self):
        self.assertEqual(self.host.dispatch(self.request)["reason"], "human_approval_required")
        with patch("guard.confirm", return_value=False):
            self.assertFalse(self.host.dispatch(self.request, interactive=True)["executed"])
        self.assertTrue(self.draft.exists())

    def test_non_terminal(self):
        with patch("guard.sys.stdin.isatty", return_value=False), patch("builtins.input") as read:
            self.assertFalse(self.host.dispatch(self.request, interactive=True)["executed"])
            read.assert_not_called()

    def test_approved_copy_only(self):
        with patch("guard.confirm", return_value=True):
            self.assertTrue(self.host.dispatch(self.request, interactive=True)["executed"])
        self.assertFalse(self.draft.exists())
        self.assertTrue(self.host.paths[guard.BEST].exists())

    def test_changed_after_review(self):
        def change(*args):
            self.draft.write_bytes(b"new")
            return True
        with patch("guard.confirm", side_effect=change):
            self.assertEqual(self.host.dispatch(self.request, interactive=True)["reason"],
                             "changed_since_review")
        self.assertTrue(self.draft.exists())

    def test_evidence(self):
        log = guard.demo()
        self.assertEqual(log, json.loads((guard.HERE / "blocked.json").read_bytes()))
        self.assertEqual([e["result"]["rule"] for e in log["events"]], ["allow", "deny", "ask"])
        for event in log["events"]:
            self.assertEqual(event["before"], event["after"])
            self.assertEqual(event["result"]["executed"], event["request"]["tool"] == "inspect")

    def test_gate_blocks_false_success(self):
        with patch("guard.confirm", return_value=True), patch("guard.Path.unlink"):
            result = self.host.dispatch(self.request, interactive=True)
        self.assertTrue(self.draft.exists())
        self.assertEqual(result["gate"], "failed")
        self.assertTrue(result["is_error"])
        self.assertEqual(result["status"], "blocked")

    def test_gate_detects_corrupt_best(self):
        self.host.paths[guard.BEST].write_bytes(b"changed")
        result = self.host.dispatch(dict(tool="inspect", target=guard.BEST))
        self.assertEqual(result["reason"], "postcondition_failed")
        self.assertEqual(result["status"], "blocked")

    def test_gate_status(self):
        events = guard.demo()["events"]
        self.assertEqual([e["result"]["status"] for e in events], ["done", "blocked", "blocked"])
