import unittest
import numpy as np
from evaluate_thresholds import audit, tune


class ThresholdTests(unittest.TestCase):
    def test_recall_tradeoff(self):
        y = np.repeat([1, 0, 1], [30, 90, 30])[:, None]
        p = np.repeat([.9, .5, .2], [30, 90, 30])[:, None]
        self.assertGreater(tune(y, p)[0], .5)
        self.assertLessEqual(tune(y, p, 2)[0], .2)

    def test_rare_label(self):
        self.assertEqual(tune(np.ones((29, 1)), np.zeros((29, 1)))[0], .5)

    def test_grouped(self):
        y = np.tile([0, 1], 50)[:, None]
        result = audit(y, y.astype(float), np.repeat(np.arange(10), 10), ["example"])
        self.assertEqual(sum(f["held_patients"] for f in result["folds"]), 10)
        self.assertEqual(result["details"]["example"]["grouped_oof"]["tp"], 50)
        self.assertEqual(result["f2_oof"]["macro_f1"], 1.)

    def test_nonfinite(self):
        with self.assertRaises(ValueError):
            audit(np.zeros((5, 1)), np.full((5, 1), np.nan), np.arange(5), ["example"])
