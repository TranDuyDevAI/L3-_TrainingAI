import unittest

import torch
from balance import plan


class BalanceTests(unittest.TestCase):
    def test_multilabel_and_coverage(self):
        y = torch.zeros(100, 4)
        y[:40, 0] = 1
        y[:3, 1] = 1
        y[2:6, 2] = 1
        for seed in range(43, 63):
            ids, effective, weights = plan(y, seed)
            self.assertEqual(len(ids), 110)
            freq = ids.bincount(minlength=100)
            self.assertGreaterEqual(freq.min().item(), 1)
            self.assertLessEqual(freq.max().item(), 3)
            self.assertTrue((freq[40:] == 1).all())
            self.assertTrue(torch.equal(y[ids].sum(0), effective))
            self.assertTrue(((weights >= 1) & (weights <= 10)).all())
            self.assertEqual(weights[-1].item(), 1)
            self.assertTrue(torch.equal(ids, plan(y, seed)[0]))

    def test_limited_positives(self):
        y = torch.zeros(100, 2)
        self.assertEqual(len(plan(y, 42)[0]), 100)
        y[0, :] = 1
        ids, effective, _ = plan(y, 42)
        self.assertEqual(len(ids), 102)
        self.assertEqual(effective.tolist(), [3, 3])

    def test_invalid_labels(self):
        for y in [torch.tensor([[0.5]]), torch.empty(0, 14), torch.ones(3)]:
            with self.assertRaises(ValueError):
                plan(y, 42)


if __name__ == "__main__":
    unittest.main()
