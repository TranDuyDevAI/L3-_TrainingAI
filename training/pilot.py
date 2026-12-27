"""Small, CUDA-only DenseNet121 experiment. Run from repository root."""
import csv
import json
import os
import random
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from sklearn.metrics import average_precision_score, roc_auc_score
from torch import nn
from torchvision.models import densenet121

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from audit_nih import audit, lines

SEED = 42
BATCH = 8
EPOCHS = 3
LR = 0.0003
SIZE = 224
DEVICE = torch.device("cuda:0")


def dataset():
    summary = audit()
    labels = summary["labels"]
    if summary["patient_overlap"] or len(labels) != 14 or summary["images"] != 112120:
        raise ValueError("Unexpected NIH audit")
    rows = {r["Image Index"]: r for r in csv.DictReader(lines("Data_Entry_2017.csv"))}
    pool = lines("train_val_list.txt")
    patients = sorted({int(rows[f]["Patient ID"]) for f in pool})
    val_ids = set(random.Random(SEED).sample(patients, round(len(patients) * .1)))
    parts = [[], []]
    for f in pool:
        parts[int(rows[f]["Patient ID"]) in val_ids].append(f)
    if list(map(len, parts)) != [summary["train"], summary["validation"]]:
        raise ValueError("Split mismatch")
    rng = random.Random(SEED)
    train, val = [rng.sample(files, n) for files, n in zip(parts, (1000, 256))]
    if {rows[f]["Patient ID"] for f in train} & {rows[f]["Patient ID"] for f in val}:
        raise ValueError("Patient overlap")
    paths = {}
    base = Path(os.environ.get("NIH_ROOT", ROOT.parent))
    for f in base.glob("images_*/images/*.png"):
        if f.name in paths:
            raise ValueError("Duplicate image")
        paths[f.name] = f
    if paths.keys() != rows.keys():
        raise ValueError("Image inventory differs from metadata")

    def load(f):
        tags = set(rows[f]["Finding Labels"].split("|"))
        if tags != {"No Finding"} and not tags.issubset(labels):
            raise ValueError("Unexpected labels")
        with Image.open(paths[f]) as im:
            pixels = np.array(im.convert("L").resize((SIZE, SIZE), Image.Resampling.BILINEAR))
        return pixels, [int(label in tags) for label in labels]

    with ThreadPoolExecutor(max_workers=6) as workers:
        images, targets = zip(*workers.map(load, train + val))
    x = torch.from_numpy(np.stack(images)).unsqueeze(1)
    y = torch.tensor(targets, dtype=torch.float32)
    return x, y, labels, summary["patient_overlap"]


def metrics(y, prob, labels):
    scores = {}
    for i, name in enumerate(labels):
        col = y[:, i]
        if col.min() != col.max():
            scores[name] = dict(positives=int(col.sum()), auc=float(roc_auc_score(col, prob[:, i])),
                                ap=float(average_precision_score(col, prob[:, i])))
    return dict(per_label=scores, macro_auc=float(np.mean([s["auc"] for s in scores.values()])),
                macro_ap=float(np.mean([s["ap"] for s in scores.values()])), evaluated=len(scores))


def main():
    if not torch.cuda.is_available() or "RTX 4070" not in torch.cuda.get_device_name(0):
        raise RuntimeError("RTX 4070 CUDA required, no CPU fallback")
    gpu = torch.cuda.get_device_name(0)
    print(gpu, torch.__version__, torch.version.cuda, flush=True)
    torch.manual_seed(SEED)
    torch.set_num_threads(4)
    x, y, labels, overlap = dataset()
    model = densenet121(weights=None, num_classes=len(labels))
    model.features.conv0 = nn.Conv2d(1, 64, 7, 2, 3, bias=False)
    cfg = dict(pretrained=False, patient_overlap=overlap, num_outputs=model.classifier.out_features)
    check = subprocess.check_output([sys.executable, "-B", ".agents/skills/xray-preflight/scripts/check.py"],
                                    input=json.dumps(cfg).encode(), timeout=30)
    gate = json.loads(check)
    if gate != {"decision": "READY", "issues": []}:
        raise RuntimeError(gate)
    print("Preflight", gate, "images", x.shape, "targets", y.shape, flush=True)
    out = ROOT / "data" / time.strftime("pilot-%Y%m%d-%H%M%S")
    out.mkdir(exist_ok=False)
    print("Local artifacts:", out.name, flush=True)
    model = model.to(DEVICE, memory_format=torch.channels_last)
    x = x.to(DEVICE).float().div_(127.5).sub_(1)
    y = y.to(DEVICE)
    initial = model.classifier.weight.detach().clone()
    optimizer = torch.optim.AdamW(model.parameters(), lr=LR)
    loss_fn = nn.BCEWithLogitsLoss()
    report = dict(gpu=gpu, torch=str(torch.__version__), cuda=torch.version.cuda,
                  seed=SEED, train=1000, validation=256, batch=BATCH, size=SIZE,
                  lr=LR, labels=labels, audit=cfg, gate=gate, epochs=[])
    # Estimate a constant predictor strictly from training labels for comparison.
    prior = y[:1000].mean(0).clamp(1e-6, 1 - 1e-6)
    baseline = torch.logit(prior).expand_as(y[1000:])
    report["constant_val_loss"] = loss_fn(baseline, y[1000:]).item()
    report["train_positives"] = y[:1000].sum(0).int().tolist()
    report["validation_positives"] = y[1000:].sum(0).int().tolist()
    print("Constant prediction validation loss", report["constant_val_loss"], flush=True)
    best = float("inf")
    for epoch in range(1, EPOCHS + 1):
        start = time.monotonic()
        model.train()
        total = 0
        for step, idx in enumerate(torch.randperm(1000, device=DEVICE).split(BATCH), 1):
            optimizer.zero_grad(set_to_none=True)
            with torch.autocast("cuda", dtype=torch.bfloat16):
                logits = model(x[idx])
                loss = loss_fn(logits, y[idx])
            if not torch.isfinite(loss):
                raise RuntimeError("Invalid training loss")
            loss.backward()
            nn.utils.clip_grad_norm_(model.parameters(), 5, error_if_nonfinite=True)
            optimizer.step()
            total += loss.item() * len(idx)
            if step == 1 or step % 25 == 0:
                print(epoch, step, "loss", round(total/(step*BATCH), 5), logits.device, flush=True)
        model.eval()
        with torch.inference_mode():
            pred = torch.cat([model(b) for b in x[1000:].split(BATCH)])
            val = loss_fn(pred, y[1000:]).item()
            delta = (model.classifier.weight - initial).abs().max().item()
            if not np.isfinite(val) or not delta > 0 or not pred.is_cuda:
                raise RuntimeError("Invalid validation or missing GPU update")
            item = dict(epoch=epoch, train_loss=total/1000, val_loss=val, max_head_change=delta,
                        **metrics(y[1000:].cpu().numpy(), pred.sigmoid().cpu().numpy(), labels))
            item["seconds"] = round(time.monotonic()-start, 2)
            report["epochs"].append(item)
            print({k:v for k,v in item.items() if k != "per_label"}, flush=True)
            if val < best:
                best = val
                report["best_epoch"] = epoch
                torch.save(dict(state=model.state_dict(), epoch=epoch, labels=labels), out / "best.pth")
    saved = torch.load(out / "best.pth", map_location=DEVICE, weights_only=True)
    model.load_state_dict(saved["state"])
    with torch.inference_mode():
        reloaded = torch.cat([model(b) for b in x[1000:].split(BATCH)])
        if abs(loss_fn(reloaded, y[1000:]).item() - best) > 1e-5:
            raise RuntimeError("Checkpoint did not reproduce best validation loss")
    report.update(peak_mib=round(torch.cuda.max_memory_allocated()/2**20), checkpoint_verified=True)
    (out / "metrics.json").write_text(json.dumps(report, indent=2, allow_nan=False)+"\n")
    print("Best epoch", report["best_epoch"], "peak MiB", report["peak_mib"], "reload OK")


if __name__ == "__main__":
    main()
