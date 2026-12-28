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


def tune(y, p):
    thresholds = np.full(y.shape[1], 0.5)
    for j in range(y.shape[1]):
        if y[:, j].sum() < 30:
            continue
        grid = np.arange(1, 100) / 100
        guesses = p[:, j, None] >= grid
        f1 = 2 * (guesses * y[:, j, None]).sum(0) / (guesses.sum(0) + y[:, j].sum())
        thresholds[j] = grid[np.argmax(f1)]
    return thresholds


def score(y, guess):
    prec, rec, f1, _ = precision_recall_fscore_support(y, guess, average="macro", zero_division=0)
    return dict(macro_precision=float(prec), macro_recall=float(rec), macro_f1=float(f1),
                label_accuracy=float((guess == y).mean()), exact_match=float((guess == y).all(1).mean()))


@torch.inference_mode()
def main():
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--extended", action="store_true")
    mode.add_argument("--transfer", action="store_true")
    mode.add_argument("--refine", action="store_true")
    args = parser.parse_args()
    if args.refine:
        args.transfer = True
    os.chdir(ROOT)
    base = ROOT / "data/full4070"
    out = ROOT / "data/full4070_30" if args.extended else base
    if args.transfer:
        out = base = ROOT / "data/transfer320"
    if args.refine:
        out = ROOT / "data/refine320"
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
    pred = np.zeros_like(y, dtype=bool)
    for fit, held in GroupKFold(5).split(y, groups=groups):
        if set(groups[fit]) & set(groups[held]):
            raise ValueError("Group overlap")
        pred[held] = p[held] >= tune(y[fit], p[fit])
    result = dict(epoch=state["epoch"], **metrics(y, p, LABELS), fixed=score(y, p >= .5),
                  grouped_oof=score(y, pred), all_negative=score(y, np.zeros_like(y)),
                  candidate_thresholds=dict(zip(LABELS, tune(y, p).tolist())))
    print({k:v for k,v in result.items() if k not in ("per_label", "candidate_thresholds")})
    (out / "thresholds.json").write_text(json.dumps(result, indent=2, allow_nan=False)+"\n")


if __name__ == "__main__":
    main()
