import unittest
import torch
from augmentation import enhance, clean, POLICY


class Augmentation(unittest.TestCase):
    def test_seed_range_and_independence(self):
        x = torch.linspace(-1,1,256).reshape(1,1,16,16).repeat(24,1,1,1)
        original = x.clone()
        torch.manual_seed(42)
        result = enhance(x)
        torch.manual_seed(42)
        self.assertTrue(torch.equal(result, enhance(x)))
        self.assertTrue(torch.equal(x, original))
        self.assertTrue((result.abs() <= 1).all())
        self.assertGreater(result.unique(dim=0).size(0), 1)

    def test_disabled(self):
        x = torch.rand(8,1,16,16)
        self.assertTrue(torch.equal(x, enhance(x, dict(POLICY, intensity_probability=0, noise_probability=0))))

    def test_duplicates(self):
        a = torch.arange(256,dtype=torch.uint8).reshape(1,1,16,16)
        b = a.flip(-1)
        labels = torch.zeros(2,1)
        keep, report = clean(torch.cat([a,a,b]),2,labels)
        self.assertEqual(report["train"]["repeated_rows"],1)
        self.assertEqual(keep.tolist(), [0])
        keep, report = clean(torch.cat([a,b,a]),2,labels)
        self.assertEqual(keep.tolist(), [1])
        self.assertEqual(report["shared_pixel_hashes"],1)
        with self.assertRaises(ValueError):
            clean(torch.cat([a,torch.zeros_like(b)]),1,labels)

    def test_conflicting_labels(self):
        a = torch.arange(256,dtype=torch.uint8).reshape(1,1,16,16)
        keep, report = clean(torch.cat([a,a,a.flip(-1),a.flip(-2)]),3,torch.tensor([[1],[0],[1]]))
        self.assertEqual(keep.tolist(), [2])
        self.assertEqual(report["conflicting_train_groups"],1)
