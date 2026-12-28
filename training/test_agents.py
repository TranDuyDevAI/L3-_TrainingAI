import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import agents
import autotune


class Roles(unittest.TestCase):
    def test_invalid_action(self):
        for bad in [{"choice": "run", "reason": "bad"}, {"choice": "A", "reason": ""},
                    {"choice": "A", "reason": "ok", "command": "anything"}]:
            with self.assertRaises(ValueError):
                agents.validate(bad, ["A"])

    def test_isolation(self):
        self.assertNotEqual(autotune.folder(1), autotune.folder(1, agent_mode=True))
        self.assertEqual(autotune.folder(0), autotune.folder(0, agent_mode=True))

    def test_plan_resume(self):
        state = dict(best={}, trials=[dict(choice="A")])
        with TemporaryDirectory() as d, patch.object(agents, "ask", return_value=dict(choice="B", reason="try")) as ask:
            for _ in range(2):
                self.assertEqual(agents.plan(Path(d), 2, state)["choice"], "B")
            ask.assert_called_once()
            self.assertNotIn("A", ask.call_args.args[2])

    def test_wrong_review(self):
        with TemporaryDirectory() as d, patch.object(agents, "ask", return_value=dict(choice="improve", reason="bad")):
            scores = dict(macro_ap=.2)
            (Path(d) / "metrics.json").write_text(json.dumps([scores]))
            review = agents.review(Path(d), dict(macro_ap=.3), scores)
            self.assertEqual(review["verdict"], "regress")
            self.assertFalse(review["agent_agrees"])
            self.assertNotEqual(review["feedback"], "bad")
