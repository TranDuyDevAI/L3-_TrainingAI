import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from H01.demo import Scripted
from H01.model import ReferenceModel
from H01.runtime import run, load_policy, POLICY
from A04 import runtime as existing

AUDIT={"pretrained":False,"patient_overlap":0,"num_outputs":14}


class HarnessTests(TestCase):
    def test_ready_block_real_validator(self):
        for data,decision in [(AUDIT,"READY"),(dict(AUDIT,patient_overlap=4),"BLOCK"),(dict(AUDIT,pretrained=True),"BLOCK")]:
            r=run(data)
            self.assertEqual(r["status"],"done")
            self.assertEqual(r["result"]["decision"],decision)
            self.assertEqual(r["turns"],3)
            self.assertEqual(r["tokens"],0)
            self.assertIn("resource_loaded",[v["kind"] for v in r["events"]])

    def test_permissions(self):
        for name,reason in [("start_training","approval_required"),("delete_checkpoint","tool_denied"),
                            ("shell","tool_denied"),("preflight_check","skill_not_active")]:
            r=run(AUDIT,Scripted(dict(action="call_tool",name=name,decision="pending")))
            self.assertEqual(r["reason"],reason)
            self.assertNotIn("resource_loaded",[v["kind"] for v in r["events"]])

    def test_model_cannot_finish_before_evidence(self):
        r=run(AUDIT,Scripted(dict(action="finish",name="none",decision="READY")))
        self.assertEqual(r["reason"],"completion_gate")

    def test_limit_and_no_policy_expansion(self):
        cfg=json.loads(POLICY.read_text())
        with TemporaryDirectory() as d:
            p=Path(d)/"policy.json"
            cfg["limits"]["turns"]=1; p.write_text(json.dumps(cfg))
            self.assertEqual(run(AUDIT,policy=p)["reason"],"max_turns")
            cfg["tools"]["start_training"]="allow"; p.write_text(json.dumps(cfg))
            with self.assertRaises(ValueError): load_policy(p)

    def test_repeat(self):
        r=run(AUDIT,Scripted(dict(action="select_skill",name="xray-preflight",decision="pending")))
        self.assertEqual(r["reason"],"repeat")

    def test_audit_path_not_allowed(self):
        self.assertEqual(run(dict(AUDIT,path="data/private"))["reason"],"invalid_audit")

    def test_existing_A04_harness_policy(self):
        # Exercise the earlier real controller/verification with explicit fixture model responses.
        existing.validate(existing.CONFIG)
        def fixture(text,cap,timeout,available):
            action=available[0]
            return dict(done_reason="stop",response=json.dumps({"action":action,
                "answer":"plateau" if action=="finish" else "pending"}),prompt_eval_count=20,eval_count=5)
        r=existing.run("plan",call=fixture)
        self.assertEqual(r["status"],"planned")
        self.assertEqual(r["agent"]["result"]["reason"],"plateau")
        self.assertEqual(existing.run("execute")["reason"],"approval_required")
