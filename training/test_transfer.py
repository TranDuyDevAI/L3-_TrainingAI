import unittest

import torch
import transfer
from train_full import should_stop


class TransferTests(unittest.TestCase):
    def test_bce_limit(self):
        fn = transfer.AsymmetricLoss(dict(gamma_neg=0, gamma_pos=0, clip=0))
        z = torch.tensor([-5., 0., 5.])
        y = torch.tensor([0., 1., 0.])
        torch.testing.assert_close(fn(z, y), torch.nn.functional.binary_cross_entropy_with_logits(z, y))

    def test_asl(self):
        fn = transfer.AsymmetricLoss(transfer.config())
        z = torch.tensor([-100., 100., 0., 0.], requires_grad=True)
        loss = fn(z, torch.tensor([1., 0., 1., 0.]))
        loss.backward()
        self.assertTrue(torch.isfinite(z.grad).all())
        self.assertLess(z.grad[2], 0)
        self.assertGreater(z.grad[3], 0)

    def test_guard(self):
        for args in [(True,14), (1,14), (0,15)]:
            with self.assertRaises(ValueError):
                transfer.build(*args, initialize=False)

    def test_patience(self):
        h = [dict(epoch=i, macro_ap=0.1) for i in range(1,8)]
        self.assertFalse(should_stop(h[:-1], 6, 0))
        self.assertTrue(should_stop(h, 6, 0))

    def test_rgb(self):
        x = transfer.Normalize("cpu")(torch.zeros(2,1,320,320))
        self.assertEqual(x.shape,(2,3,320,320))
        self.assertTrue(torch.isfinite(x).all())

    def test_plateau_resume(self):
        optimizer = torch.optim.AdamW([torch.nn.Parameter(torch.zeros(1))], lr=3e-5)
        cfg = dict(lr_patience=1, factor=.5, min_lr=1e-6)
        scheduler = transfer.plateau(optimizer, cfg)
        scheduler.step(.2678)
        scheduler.step(.2649)
        self.assertEqual(optimizer.param_groups[0]["lr"], 3e-5)
        restored = transfer.plateau(optimizer, cfg)
        restored.load_state_dict(scheduler.state_dict())
        restored.step(.2602)
        self.assertEqual(optimizer.param_groups[0]["lr"], 1.5e-5)
        restored.step(.27)
        self.assertEqual(restored.num_bad_epochs, 0)
