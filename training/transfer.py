"""ImageNet initialization and multi-label asymmetric loss for the transfer run."""
from pathlib import Path

import torch
from torch import nn
from torchvision.models import DenseNet121_Weights, densenet121


def config():
    import yaml
    cfg = yaml.safe_load(Path(__file__).with_name("config.yaml").read_text(encoding="utf8"))
    for key in ("epochs", "batch_size", "image_size", "patience"):
        if type(cfg[key]) is not int or cfg[key] < 1:
            raise ValueError(key)
    if not (0 < cfg["min_lr"] <= cfg["learning_rate"] < 1 and 0 <= cfg["weight_decay"] < 1
            and 0 <= cfg["oversampling"] <= 1 and 0 <= cfg["clip"] < 1
            and cfg["image_size"] >= 64 and cfg["gamma_neg"] >= 0 and cfg["gamma_pos"] >= 0):
        raise ValueError("Invalid transfer configuration")
    return cfg


def build(overlap, outputs, initialize=True):
    if type(overlap) is not int or overlap != 0 or outputs != 14:
        raise ValueError("Transfer preflight: invalid patient split or output count")
    weights = DenseNet121_Weights.IMAGENET1K_V1 if initialize else None
    model = densenet121(weights=weights)
    model.classifier = nn.Linear(model.classifier.in_features, outputs)
    return model


class Normalize:
    def __init__(self, device):
        transform = DenseNet121_Weights.IMAGENET1K_V1.transforms()
        self.mean = torch.tensor(transform.mean, device=device).view(1, 3, 1, 1)
        self.std = torch.tensor(transform.std, device=device).view(1, 3, 1, 1)

    def __call__(self, x):
        # Convert augmented [-1, 1] grayscale to RGB by broadcasting.
        return (((x + 1) * .5 - self.mean) / self.std).contiguous(memory_format=torch.channels_last)


class AsymmetricLoss(nn.Module):
    def __init__(self, cfg):
        super().__init__()
        self.neg, self.pos, self.clip = cfg["gamma_neg"], cfg["gamma_pos"], cfg["clip"]

    def forward(self, logits, targets):
        logits = logits.float()
        p = logits.sigmoid()
        q = ((-logits).sigmoid() + self.clip).clamp(max=1)
        positive = (1 - p).pow(self.pos) * nn.functional.softplus(-logits)
        negative = (1 - q).pow(self.neg) * (-q.log() if self.clip else nn.functional.softplus(logits))
        return (targets * positive + (1 - targets) * negative).mean()


def plateau(optimizer, cfg):
    return torch.optim.lr_scheduler.ReduceLROnPlateau(
        optimizer, mode="max", factor=cfg["factor"], patience=cfg["lr_patience"],
        threshold=0, min_lr=cfg["min_lr"])
