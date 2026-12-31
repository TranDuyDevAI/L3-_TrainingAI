import json
import unittest
from AG05 import context as c


class Budget(unittest.TestCase):
    def test_threshold(self):
        data, history = c.load()
        for used, expected in [(0, False), (767, False), (768, True), (1024, True)]:
            prompt, compact = c.next_prompt(data, history, used)
            self.assertEqual(compact, expected)
            self.assertTrue(prompt.startswith(c.PREFIX))
            body = json.loads(prompt[len(c.PREFIX):].splitlines()[0])
            self.assertEqual(body["CURRENT"], data)
            self.assertEqual(body["history"], [] if expected else history)
            self.assertEqual("tool_result" in prompt, not expected)

    def test_large_current(self):
        with self.assertRaises(ValueError):
            c.next_prompt({"trials": [1] * 2048}, [], 800)

    def test_measurement(self):
        log = json.loads((c.HERE / "usage.json").read_bytes())
        replies = iter([log["before"], log["after"], log["control"]])
        prompts = []
        def replay(prompt, choices):
            prompts.append(prompt)
            return next(replies)
        self.assertEqual(c.run(replay), log)
        self.assertTrue(log["compacted"])
        self.assertGreaterEqual(log["used"], 768)
        self.assertEqual(prompts[1].splitlines()[-1], prompts[2].splitlines()[-1])
        self.assertEqual(len({log[k]["prefix_sha256"] for k in ("before","after","control")}), 1)
        self.assertLess(log["after"]["input_tokens"], log["control"]["input_tokens"])
