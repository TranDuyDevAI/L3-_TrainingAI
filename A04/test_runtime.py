import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import runtime as rt


def replay(text, cap, remaining, available):
    action = available[0]
    answer = "plateau" if action == "finish" else "pending"
    return dict(done_reason="stop", prompt_eval_count=10, eval_count=5,
                response=json.dumps(dict(action=action, answer=answer)))


class Runtime(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.path = Path(tmp.name) / rt.REPORT.name
        target = patch.object(rt, "REPORT", self.path)
        target.start()
        self.addCleanup(target.stop)

    def test_default_read_only(self):
        result = rt.run(call=replay)
        self.assertEqual(result["status"], "planned")
        self.assertEqual(set(result["agent"]["facts"]), {"summary", "trials"})
        self.assertFalse(self.path.exists())

    def test_no_approval(self):
        self.assertEqual(rt.run("execute", call=self.fail)["reason"], "approval_required")
        self.assertEqual(rt.run("plan", "yes", self.fail)["reason"], "invalid_mode")

    def test_wrong_plan(self):
        self.assertEqual(rt.run("execute", "wrong", replay)["reason"], "plan_mismatch")
        self.assertFalse(self.path.exists())

    def test_create_once(self):
        plan = rt.run(call=replay)
        key = plan["plan_id"]
        self.assertEqual(rt.run("execute", key, replay)["status"], "created")
        self.assertEqual(hashlib.sha256(self.path.read_bytes()).hexdigest(), key)
        self.assertEqual(json.loads(self.path.read_bytes()), plan["plan"])
        self.path.write_bytes(b"existing")
        self.assertEqual(rt.run("execute", key, replay)["reason"], "already_exists")
        self.assertEqual(self.path.read_bytes(), b"existing")

    def test_model_cannot_export(self):
        def rogue(*args):
            reply = replay(*args)
            reply["response"] = json.dumps(dict(action="export_report", answer="pending"))
            return reply
        result = rt.run("execute", rt.run(call=replay)["plan_id"], rogue)
        self.assertEqual(result["reason"], "invalid_output")
        self.assertFalse(self.path.exists())

    def test_config(self):
        for override in (dict(default_mode="execute"), dict(model_tools={"shell": "write"}),
                         dict(limits=dict(rt.loop.LIMITS, turns=100))):
            with self.assertRaises(ValueError):
                rt.validate(dict(rt.CONFIG, **override))

    def test_live_evidence(self):
        plan = json.loads((rt.HERE / "plan.json").read_bytes())
        self.assertEqual(plan["agent"]["reason"], "verified")
        self.assertEqual(plan["plan"], rt.run(call=replay)["plan"])
        self.assertEqual(plan["plan_id"], rt.run(call=replay)["plan_id"])
        self.assertEqual(json.loads((rt.HERE / "denied.json").read_bytes())["reason"],
                         "approval_required")
