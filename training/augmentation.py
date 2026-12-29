"""Train-only intensity augmentation and read-only cache checks."""
import hashlib
import numpy as np
import torch

POLICY = dict(version=1, gamma_delta=.12, brightness=.035, noise_std=.012,
              intensity_probability=.65, noise_probability=.25)


def enhance(x, policy=POLICY):
    """Input and output are NCHW grayscale in [-1,1]. Never modify cached pixels."""
    if x.ndim != 4 or x.shape[1] != 1 or not x.is_floating_point():
        raise ValueError("Expected floating N x 1 x H x W")
    def draw():
        return torch.rand((len(x), 1, 1, 1), device=x.device, dtype=x.dtype)
    gamma = 1 + (2*draw()-1)*policy["gamma_delta"]
    shift = (2*draw()-1)*policy["brightness"]
    transformed = ((x+1)*.5).clamp(0, 1).pow(gamma) + shift
    result = torch.where(draw() < policy["intensity_probability"], transformed*2-1, x)
    noise = torch.randn_like(x) * (2*policy["noise_std"])
    return (result + noise * (draw() < policy["noise_probability"])).clamp(-1, 1)


def clean(x, n, targets):
    if x.dtype != torch.uint8 or x.ndim != 4 or x.shape[1] != 1 or not 0 < n < len(x):
        raise ValueError("Invalid cache or partition")
    report = {}
    train = {}
    conflicts = set()
    index = 0
    for name, part in (("train", x[:n]), ("validation", x[n:])):
        seen = set()
        flat = 0
        low = 0
        for batch in part.split(256):
            pixels = batch.numpy().reshape(len(batch), -1)
            span = np.ptp(pixels, axis=1)
            flat += int((span == 0).sum())
            low += int((span < 16).sum())
            for row in pixels:
                digest = hashlib.sha256(row).digest()
                if name == "train":
                    first = train.setdefault(digest, index)
                    if first != index and not torch.equal(targets[first], targets[index]):
                        conflicts.add(digest)
                    index += 1
                seen.add(digest)
        report[name] = dict(images=len(part), uniform=flat, range_under_16=low,
                            repeated_rows=len(part)-len(seen))
    overlap = train.keys() & seen
    retained = [idx for key, idx in train.items() if key not in overlap and key not in conflicts]
    report.update(shared_pixel_hashes=len(overlap), conflicting_train_groups=len(conflicts),
                  retained_train=len(retained), excluded_train=n-len(retained))
    if not retained or any(report[k]["uniform"] for k in ("train","validation")):
        raise ValueError("Review empty partition or uniform images")
    return torch.tensor(retained), report
