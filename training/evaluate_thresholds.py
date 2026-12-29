"""Validation-only threshold audit. No test images or model updates."""
import argparse
import transfer
from pilot import SIZE
import csv
import json
import os

import numpy as np
import torch
from sklearn.metrics import precision_recall_fscore_support
from sklearn.model_selection import GroupKFold
from train_full import (DEVICE, ROOT, LABELS, inventory, cache, prepare, nn, lines,
                        densenet121, metrics)


def tune(y, p, beta=1):
    thresholds = np.full(y.shape[1], 0.5)
    for j in range(y.shape[1]):
        if y[:, j].sum() < 30:
            continue
        grid = np.arange(1, 100) / 100
        guesses = p[:, j, None] >= grid
        fb = (1 + beta**2) * (guesses * y[:, j, None]).sum(0) / (guesses.sum(0) + beta**2 * y[:, j].sum())
        thresholds[j] = grid[np.argmax(fb)]
    return thresholds


def score(y, guess):
    prec, rec, f1, _ = precision_recall_fscore_support(y, guess, average="macro", zero_division=0)
    return dict(macro_precision=float(prec), macro_recall=float(rec), macro_f1=float(f1),
                label_accuracy=float((guess == y).mean()), exact_match=float((guess == y).all(1).mean()))


def audit(y, p, groups, names):
    if (p.shape != y.shape or len(names) != p.shape[1] or len(groups) != len(y)
            or not np.isfinite(p).all() or not ((p >= 0) & (p <= 1)).all()
            or not np.isin(y, [0, 1]).all()):
        raise ValueError("Invalid scores or labels")
    guesses = {"fixed": p >= .5, "grouped_oof": np.zeros_like(y, dtype=bool),
               "f2_oof": np.zeros_like(y, dtype=bool)}
    folds = []
    seen = np.zeros(len(y), dtype=int)
    for fit, held in GroupKFold(5).split(y, groups=groups):
        if set(groups[fit]) & set(groups[held]):
            raise ValueError("Group overlap")
        seen[held] += 1
        fold = dict(held_images=len(held), held_patients=len(set(groups[held])))
        for key, beta in [("grouped_oof", 1), ("f2_oof", 2)]:
            cut = tune(y[fit], p[fit], beta)
            guesses[key][held] = p[held] >= cut
            fold[key] = dict(zip(names, cut.tolist()))
        folds.append(fold)
    if not (seen == 1).all():
        raise ValueError("Incomplete validation")
    details = {}
    for j, label in enumerate(names):
        row = dict(positives=int(y[:, j].sum()))
        for key, guess in guesses.items():
            tp = int((guess[:, j] * y[:, j]).sum())
            fp = int(guess[:, j].sum()) - tp
            fn = row["positives"] - tp
            row[key] = dict(tp=tp, fp=fp, fn=fn, precision=tp/max(tp+fp, 1),
                            recall=tp/max(tp+fn, 1), f1=2*tp/max(2*tp+fp+fn, 1))
        details[label] = row
    return dict(images=len(y), patients=len(set(groups)), folds=folds, details=details,
                **{key: score(y, guess) for key, guess in guesses.items()},
                all_negative=score(y, np.zeros_like(y)),
                candidate_thresholds=dict(zip(names, tune(y, p).tolist())),
                candidate_f2=dict(zip(names, tune(y, p, 2).tolist())))


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--extended", action="store_true")
    mode.add_argument("--transfer", action="store_true")
    mode.add_argument("--refine", action="store_true")
    mode.add_argument("--augment", action="store_true")
    mode.add_argument("--refine-augmented", action="store_true")
    args = parser.parse_args()
    if args.refine_augmented:
        args.augment = True
    if args.refine or args.augment:
        args.transfer = True
    os.chdir(ROOT)
    base = ROOT / "data/full4070"
    out = ROOT / "data/full4070_30" if args.extended else base
    if args.transfer:
        out = base = ROOT / "data/transfer320"
    if args.refine:
        out = ROOT / "data/refine320"
    if args.augment:
        out = ROOT / "data/augmented320"
    if args.refine_augmented:
        out = ROOT / "data/refine_augmented320"
    state = torch.load(out / "best.pth", weights_only=True, map_location="cpu")
    cfg = state["config"].get("transfer")
    if bool(cfg) != args.transfer:
        raise ValueError("Unexpected checkpoint type")
    size = cfg["image_size"] if cfg else SIZE
    paths, labels, n, key, stats = inventory(False, size)
    if state["config"]["fingerprint"] != key or state["config"]["labels"] != LABELS:
        raise ValueError("Checkpoint mismatch")
    if cfg:
        model = transfer.build(stats["patient_overlap"], len(LABELS), initialize=False)
        normalize = transfer.Normalize(DEVICE)
    else:
        model = densenet121(weights=None, num_classes=14)
        model.features.conv0 = nn.Conv2d(1, 64, 7, 2, 3, bias=False)
        normalize = nn.Identity()
    model.load_state_dict(state["model"])
    model.to(DEVICE, memory_format=torch.channels_last).eval()
    x = cache(paths, key, base, size)[n:]
    y = labels[n:].numpy()
    p = torch.cat([model(normalize(prepare(b, False))).sigmoid().cpu() for b in x.split(cfg["batch_size"] if cfg else 32)]).numpy()
    ids = {r["Image Index"]: r["Patient ID"] for r in csv.DictReader(lines("Data_Entry_2017.csv"))}
    groups = np.array([ids[f.name] for f in paths[n:]])
    result = dict(epoch=state["epoch"], **metrics(y, p, LABELS), **audit(y, p, groups, LABELS))
    print({k:v for k,v in result.items() if k in ("epoch","fixed","grouped_oof","f2_oof","macro_ap","macro_auc","patients")})
    (out / "thresholds.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
