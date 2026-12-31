import json
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from threading import Barrier
from unittest.mock import patch
from AG03 import host
from AG03.demo import demo, proposal


class Tests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name)/"test.db"
        self.req = host.payload("claude-opus-5-5", [{"role":"user","content":"Read"}], "inspect")

    def test_saved_batch(self):
        log = demo(self.db)
        self.assertEqual(log, json.loads(Path(__file__).with_name("trace.json").read_bytes()))
        messages = log["next_request"]["messages"]
        self.assertEqual([m["role"] for m in messages], ["user", "assistant", "user"])
        results = messages[-1]["content"]
        self.assertEqual([r["tool_use_id"] for r in results], [c["id"] for c in messages[-2]["content"]])
        self.assertEqual([r["is_error"] for r in results], [False,False,True])
        self.assertIn("schema", results[-1]["content"])
        self.assertEqual(log["rows"],1)
        self.assertEqual([a[-1]["content"][0]["is_error"] for a in log["write_attempts"]],[False,False,True])

    def test_parallel_failure(self):
        barrier = Barrier(2, timeout=3)
        def fake(call, *args):
            barrier.wait()
            if call["id"] == "x":
                raise RuntimeError("secret")
            return False, {"ok": True}
        with patch.object(host, "execute", side_effect=fake):
            msg = proposal(("x","get_trial",{}),("y","list_trials",{}))
            blocks = host.follow_up(self.req,msg,"inspect",self.db)["messages"][-1]["content"]
        self.assertEqual([b["is_error"] for b in blocks], [True,False])
        self.assertNotIn("secret",str(blocks))

    def test_duplicate_id(self):
        msg = proposal(("x","list_trials",{}),("x","get_trial",{}))
        with self.assertRaises(ValueError):
            host.follow_up(self.req,msg,"inspect",self.db)

    def test_page(self):
        msg = proposal(("p","list_trials",{"page":2}))
        block = host.follow_up(self.req,msg,"inspect",self.db)["messages"][-1]["content"][0]
        self.assertEqual(json.loads(block["content"]),dict(ids=[host.IDS[2]],next_page=None))

    def test_permissions_and_key(self):
        msg = proposal(("w","bookmark_trial",{"trial_id":host.IDS[0]}))
        for task in ("inspect","bookmark"):
            req = host.payload("model",[],task)
            self.assertTrue(host.follow_up(req,msg,task,self.db)["messages"][-1]["content"][0]["is_error"])
        self.assertFalse(self.db.exists())

    def test_strict_choice(self):
        for model in ("claude-opus-5-5","claude-sonnet-5-5"):
            for enabled in (True,False):
                req = host.payload(model,[],"inspect",enabled)
                self.assertEqual(req["tool_choice"],{"type":"auto" if enabled else "none"})
                self.assertTrue(all(t["strict"] for t in req["tools"]))
                self.assertEqual({t["name"] for t in req["tools"]},{"list_trials","get_trial"})
                msg = proposal(("p","list_trials",{"page":1}))
                self.assertEqual(host.follow_up(req,msg,"inspect",self.db)["messages"][-1]["content"][0]["is_error"],not enabled)
        self.assertNotIn("tools",host.payload("model",[],"chat"))
