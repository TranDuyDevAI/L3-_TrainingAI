import unittest
from autotune import select, LIMIT


class TestSelection(unittest.TestCase):
    def setUp(self):
        self.state = dict(winner=0, best={"macro_ap": .25}, anchor=.25, stale=0)

    def test_plateau(self):
        for i in range(1, LIMIT+1):
            select(self.state, i, {"macro_ap": .24})
        self.assertEqual(self.state["winner"], 0)
        self.assertEqual(self.state["stale"], LIMIT)

    def test_small_gains_accumulate(self):
        select(self.state, 1, {"macro_ap": .2506})
        self.assertEqual(self.state["winner"], 1)
        self.assertEqual(self.state["stale"], 1)
        select(self.state, 2, {"macro_ap": .2512})
        self.assertEqual(self.state["winner"], 2)
        self.assertEqual(self.state["stale"], 0)
        select(self.state, 3, {"macro_ap": .2512})
        self.assertEqual(self.state["winner"], 2)
