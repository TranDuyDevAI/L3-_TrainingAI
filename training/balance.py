"""Bounded multi-label oversampling for the training split only."""
import torch

EXTRA_FRACTION = 0.10
MAX_EXTRA = 2


def plan(train_y, seed, fraction=EXTRA_FRACTION):
    """Return shuffled row indices, positive counts and loss weights for one epoch."""
    if (train_y.ndim != 2 or len(train_y) == 0 or train_y.size(1) == 0
            or not ((train_y == 0) | (train_y == 1)).all()):
        raise ValueError("Expected a nonempty binary label matrix")
    y = train_y.cpu().float()
    n = len(y)
    rng = torch.Generator().manual_seed(seed)
    counts = y.sum(0)
    priority = (y / counts.clamp_min(1)).amax(1)
    eligible = torch.where(priority > 0)[0]
    budget = min(round(n * fraction), len(eligible) * MAX_EXTRA)
    selections = [torch.arange(n)]
    for turn in range(MAX_EXTRA):
        # Independent passes without replacement bound each image's exposure.
        take = (budget + MAX_EXTRA - turn - 1) // (MAX_EXTRA - turn)
        if not take:
            break
        picks = torch.multinomial(priority[eligible], take, replacement=False, generator=rng)
        selections.append(eligible[picks])
        budget -= take
    ids = torch.cat(selections)
    ids = ids[torch.randperm(len(ids), generator=rng)]
    effective = y[ids].sum(0)
    # Keep the original square-root cost target, compensating for extra positives.
    # Images carrying other labels are counted in both numerator and denominator.
    base_odds = (n - counts) / counts.clamp_min(1)
    sampled_odds = (len(ids) - effective) / effective.clamp_min(1)
    weights = (sampled_odds / base_odds.clamp_min(1).sqrt()).clamp(1, 10)
    weights[counts == 0] = 1
    return ids, effective.int(), weights
