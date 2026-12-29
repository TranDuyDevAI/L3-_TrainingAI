import json
import unittest
from loop import run, bounded_call


def fake(*actions, stop="stop"):
    items = iter(actions)
    def call(*_):
        action = next(items)
        return dict(done_reason=stop, prompt_eval_count=11, eval_count=4,
                    response=json.dumps(dict(action=action, answer="plateau" if action=="finish" else "pending")))
    return call


class Loop(unittest.TestCase):
    def test_limits(self):
        for key, reason in [("turns","max_turns"), ("tokens","token_budget"), ("seconds","deadline")]:
            self.assertEqual(run(limits={key:0}, call=fake())["reason"], reason)

    def test_reasons(self):
        for reason in ["length","max_tokens","refusal","pause_turn","stop_sequence","other"]:
            expected = {"length":"max_tokens","other":"unknown_stop"}.get(reason, reason)
            s = run(call=fake("summary", stop=reason))
            self.assertEqual((s["reason"], s["facts"]), (expected, {}))

    def test_gate(self):
        s = run(call=fake("finish", "trials", "summary", "finish"))
        self.assertEqual(s["events"][0]["gate"], "failed")
        self.assertEqual((s["reason"], s["tokens"]), ("verified", 60))

    def test_loop(self):
        for middle, reason in [("summary","repeat"),("trials","oscillation")]:
            s = run(call=fake("summary", middle, "summary"))
            self.assertEqual(s["reason"], reason)
            self.assertNotIn("tool_result", s["events"][-1])

    def test_bad_tool(self):
        self.assertEqual(run(call=fake("train"))["reason"], "invalid_output")

    def test_timeout(self):
        def timeout(*_):
            raise TimeoutError
        self.assertEqual(run(call=timeout)["reason"], "deadline")
