"""Full NIH run. Windows launcher: TRAIN_4070.bat. Never uses a CPU fallback."""
import argparse
import csv
import hashlib
import json
import math
import os
import random
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

# VS Code can launch this file with the Windows Python 3.15 shim.
# Use the same CUDA environment as TRAIN_4070.bat before importing packages.
if __name__ == "__main__" and sys.platform == "win32" and sys.version_info[:2] == (3, 15):
    venv = Path(__file__).resolve().parents[1] / ".venv"
    python = venv / "Scripts" / "python.exe"
    if not python.is_file() or Path(sys.prefix).resolve() == venv.resolve():
        sys.exit("Use a Python 3.13 CUDA .venv as described in training/README.md")
    print("Using project CUDA interpreter:", python, flush=True)
    sys.exit(subprocess.call([str(python), "-u", "-B", str(Path(__file__).resolve()), *sys.argv[1:]]))

import numpy as np
import torch
from PIL import Image
from torch import nn
from torch.utils.data import DataLoader, TensorDataset
from torchvision.models import densenet121

import transfer
import augmentation
from monitor import Stage, clock
from pilot import ROOT, DEVICE, SEED, SIZE, metrics
from audit_nih import lines, audit
from balance import plan, EXTRA_FRACTION, MAX_EXTRA

EPOCHS = 10
LR = 0.0005
LABELS = sorted("Atelectasis Cardiomegaly Consolidation Edema Effusion Emphysema Fibrosis Hernia Infiltration Mass Nodule Pleural_Thickening Pneumonia Pneumothorax".split())


def inventory(smoke, size=SIZE):
    stats = audit()
    if stats["patient_overlap"] or stats["labels"] != LABELS:
        raise ValueError("Unexpected patient overlap or label vocabulary")
    rows = {r["Image Index"]: r for r in csv.DictReader(lines("Data_Entry_2017.csv"))}
    pool = lines("train_val_list.txt")
    patients = sorted({int(rows[f]["Patient ID"]) for f in pool})
    val = set(random.Random(SEED).sample(patients, round(.1 * len(patients))))
    parts = [[], []]
    for f in pool:
        parts[int(rows[f]["Patient ID"]) in val].append(f)
    if list(map(len, parts)) != [77700, 8824] or stats["test"] != 25596:
        raise ValueError("Unexpected split sizes")
    paths = {}
    for path in Path(os.environ.get("NIH_ROOT", ROOT.parent)).glob("images_*/images/*.png"):
        if path.name in paths:
            raise ValueError("Duplicate PNG")
        paths[path.name] = path
    if paths.keys() != rows.keys():
        raise ValueError("Check NIH_ROOT and images_001 through images_012")
    if smoke:
        parts = [random.Random(SEED).sample(g, n) for g, n in zip(parts, (96, 64))]
    inputs, targets = [], []
    fingerprint = hashlib.sha256(f"gray-bilinear-{size}-v1".encode())
    for f in parts[0] + parts[1]:
        tags = set(rows[f]["Finding Labels"].split("|"))
        if tags != {"No Finding"} and not tags.issubset(LABELS):
            raise ValueError("Unknown label")
        inputs.append(paths[f])
        targets.append([int(l in tags) for l in LABELS])
        fingerprint.update(f"{f}|{rows[f]['Finding Labels']}|{paths[f].stat().st_size}\n".encode())
    return inputs, torch.tensor(targets, dtype=torch.float32), len(parts[0]), fingerprint.hexdigest(), stats


def decode(path, size):
    with Image.open(path) as im:
        return np.array(im.convert("L").resize((size, size), Image.Resampling.BILINEAR))


def cache(paths, key, out, size=SIZE):
    dest = out / (key + ".npy")
    shape = (len(paths), size, size)
    if not dest.exists():
        tmp = dest.with_suffix(".partial")
        array = np.lib.format.open_memmap(tmp, mode="w+", dtype=np.uint8, shape=shape)
        with Stage("Cache / CPU", len(paths)) as bar, ThreadPoolExecutor(6) as workers:
            for i in range(0, len(paths), 256):
                batch = paths[i:i+256]
                array[i:i+len(batch)] = np.stack(list(workers.map(lambda path: decode(path, size), batch)))
                bar.update(i+len(batch), "Decoding PNG and resizing on CPU")
        array.flush()
        del array
        os.replace(tmp, dest)
    print("Loading cached images:", len(paths))
    array = np.load(dest, mmap_mode="c", allow_pickle=False)
    if array.shape != shape or array.dtype != np.uint8:
        raise ValueError("Bad local cache")
    return torch.from_numpy(array).unsqueeze(1)


def prepare(x, training):
    x = x.to(DEVICE, non_blocking=True).float().div_(127.5).sub_(1)
    if training:
        # Small geometric and contrast perturbations. Keep left/right orientation.
        n = x.size(0)
        angle = torch.empty(n, device=DEVICE).uniform_(-.07, .07)
        c, s = angle.cos(), angle.sin()
        theta = torch.stack((c, -s, s, c), 1).view(n, 2, 2)
        shifts = torch.empty(n, 2, 1, device=DEVICE).uniform_(-.035, .035)
        grid = nn.functional.affine_grid(torch.cat((theta, shifts), 2), x.shape, align_corners=False)
        x = nn.functional.grid_sample(x, grid, padding_mode="border", align_corners=False)
        x.mul_(torch.empty(n, 1, 1, 1, device=DEVICE).uniform_(.9, 1.1)).clamp_(-1, 1)
    return x


def save(obj, dest):
    tmp = dest.with_suffix(".tmp")
    torch.save(obj, tmp)
    os.replace(tmp, dest)


@torch.inference_mode()
def validate(model, loader, labels, bar, normalize=None):
    model.eval()
    logits, truth = [], []
    seen = 0
    for step, (x, y) in enumerate(loader, 1):
        features = prepare(x, False)
        logits.append(model(normalize(features) if normalize else features).cpu())
        truth.append(y)
        seen += len(y)
        bar.update(seen, f"Batch {step}/{len(loader)} | evaluating without weight updates")
    logits, y = torch.cat(logits), torch.cat(truth)
    if not torch.isfinite(logits).all():
        raise RuntimeError("Non-finite validation logits")
    correct = (logits >= 0) == y.bool()
    tp = ((logits >= 0) & y.bool()).sum(0).float()
    precision = tp / (logits >= 0).sum(0).clamp_min(1)
    recall = tp / y.sum(0).clamp_min(1)
    f1 = 2 * precision * recall / (precision + recall).clamp_min(1e-8)
    return dict(macro_precision=precision.mean().item(), macro_recall=recall.mean().item(),
                macro_f1=f1.mean().item(), val_bce=nn.functional.binary_cross_entropy_with_logits(logits, y).item(),
                label_accuracy=correct.float().mean().item(),
                exact_match=correct.all(1).float().mean().item(),
                **metrics(y.numpy(), logits.sigmoid().numpy(), labels))


def should_stop(history, patience=4, floor=10):
    best_epoch = max(history, key=lambda h: h["macro_ap"])["epoch"]
    return len(history) - max(floor, best_epoch) >= patience


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--batch", type=int, default=32, choices=(8, 16, 32))
    parser.add_argument("--extend", action="store_true", help="Continue epoch 10 up to 30 in a separate directory")
    parser.add_argument("--transfer", action="store_true", help="New ImageNet run using config.yaml")
    parser.add_argument("--refine", action="store_true", help="Restart AdamW from best transfer weights")
    import autotune, agents
    parser.add_argument("--agent-choice", choices=list(agents.OPTIONS))
    parser.add_argument("--trial", type=int, choices=range(1, len(autotune.TRIALS)+1))
    parser.add_argument("--parent", type=int, default=0)
    parser.add_argument("--augment", action="store_true", help="Separate ImageNet run with train-only intensity augmentation")
    args = parser.parse_args()
    if args.augment:
        if args.trial or args.extend:
            parser.error("Augmentation uses a separate transfer run")
        args.transfer = True
    if args.agent_choice and not args.trial:
        parser.error("Agent selection requires a trial")
    if args.trial:
        if args.refine or not 0 <= args.parent < args.trial:
            parser.error("Invalid trial parent or mode")
        args.transfer = True
    if args.refine:
        args.transfer = True
    if args.transfer and args.extend:
        parser.error("Transfer and scratch continuation are separate experiments")
    exp = transfer.config() if args.transfer else None
    original = exp
    if args.refine:
        exp = dict(exp, learning_rate=0.00003, scheduler="plateau", factor=0.5, lr_patience=1)
    if args.trial:
        rate, sampling, decay = agents.OPTIONS[args.agent_choice] if args.agent_choice else autotune.TRIALS[args.trial-1]
        exp = dict(exp, learning_rate=rate, oversampling=sampling, weight_decay=decay,
                   epochs=1 if args.smoke else 3, patience=2)
    size = exp["image_size"] if exp else SIZE
    fraction = exp["oversampling"] if exp else EXTRA_FRACTION
    if exp:
        args.batch = exp["batch_size"]
        print("ImageNet DenseNet121 / ASL", exp)
    if args.smoke and args.extend:
        parser.error("--smoke cannot extend full checkpoints")
    end = 30 if args.extend else (2 if args.smoke else EPOCHS)
    if exp and (args.trial or not args.smoke):
        end = exp["epochs"]
    os.chdir(ROOT)
    if not torch.cuda.is_available() or "RTX 4070" not in torch.cuda.get_device_name(0):
        raise RuntimeError("Expected RTX 4070 on cuda:0. Training stopped.")
    torch.set_num_threads(4)
    torch.manual_seed(SEED)
    print(torch.cuda.get_device_name(0), torch.__version__, "BF16, batch", args.batch)
    print(f"Checking split and image inventory on CPU | target {end} epochs")
    paths, y, n, key, stats = inventory(args.smoke, size)
    normalize = None
    if exp:
        model = transfer.build(stats["patient_overlap"], len(LABELS))
        normalize = transfer.Normalize(DEVICE)
    else:
        model = densenet121(weights=None, num_classes=len(LABELS))
        model.features.conv0 = nn.Conv2d(1, 64, 7, 2, 3, bias=False)
        cfg = dict(pretrained=False, patient_overlap=stats["patient_overlap"], num_outputs=model.classifier.out_features)
        gate = json.loads(subprocess.check_output([sys.executable, "-B", ".agents/skills/xray-preflight/scripts/check.py"],
                                                 input=json.dumps(cfg).encode(), timeout=30))
        if gate != {"decision": "READY", "issues": []}:
            raise ValueError(gate)
    print("READY | train", n, "| validation", len(y)-n, "| test excluded | overlap 0")
    train_y = y[:n]
    if args.augment:
        folder = ROOT / "data" / ("transfer_smoke" if args.smoke else "transfer320")
        if args.check and not (folder / (key + ".npy")).exists():
            raise ValueError("Cache unavailable for read-only check")
        if not args.check:
            folder.mkdir(exist_ok=True, parents=True)
        x = cache(paths, key, folder, size)
        keep, quality = augmentation.clean(x, n, train_y)
        train_y = train_y[keep]
        print("Cache quality", quality)
    counts = train_y.sum(0)
    if not args.smoke and (counts == 0).any():
        raise ValueError("Missing training class")
    if args.check and not (args.extend or args.refine or args.trial):
        ids, effective, weights = plan(train_y, SEED + 1, fraction)
        print("Epoch 1: label | original positives | sampled positives" + ("" if exp else " | pos_weight"))
        for label, old, new, weight in zip(LABELS, counts, effective, weights):
            print(f"{label:20} {int(old):6} {int(new):6}" + ("" if exp else f" {weight:.3f}"))
        print("No Finding:", int((train_y.sum(1) == 0).sum()), "->", int((train_y[ids].sum(1) == 0).sum()))
        print("Total draws", len(ids), "unique", ids.unique().numel(), "max repeats", ids.bincount().max().item())
        print("All-negative validation label accuracy:", 1-y[n:].mean().item())
        print("Validation positive counts:", y[n:].sum(0).int().tolist())
        print("Check only. No training started.")
        return
    out = ROOT / "data" / ("smoke4070_balanced" if args.smoke else "full4070")
    if exp:
        out = ROOT / "data" / ("transfer_smoke" if args.smoke else "transfer320")
    cache_dir = out
    if args.augment:
        out = ROOT / "data" / ("augmented_clean_smoke" if args.smoke else "augmented320")

    if args.trial:
        out = autotune.folder(args.trial, args.smoke, bool(args.agent_choice))
    if args.refine:
        refine_source = out
        if args.augment:
            out = ROOT / "data" / ("refine_augmented_smoke" if args.smoke else "refine_augmented320")
        else:
            out = ROOT / "data" / ("refine_smoke" if args.smoke else "refine320")
    if args.extend:
        out = ROOT / "data/full4070_30"
    last = out / "last.pth"
    if not args.check:
        out.mkdir(exist_ok=True, parents=True)
    model.to(DEVICE, memory_format=torch.channels_last)
    optimizer = torch.optim.AdamW(model.parameters(), lr=exp["learning_rate"] if exp else LR,
                                  weight_decay=exp["weight_decay"] if exp else .01)
    schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=end, eta_min=exp["min_lr"] if exp else 1e-6)
    history = []
    config = dict(version=2, extra_fraction=fraction, max_extra=MAX_EXTRA, fingerprint=key, labels=LABELS, epochs=end, n=n)
    if exp:
        config.update(transfer=exp, weights="IMAGENET1K_V1", loss="ASL")
    patience = exp["patience"] if exp else 4
    if args.augment:
        config["augmentation"] = augmentation.POLICY
        config["keep_hash"] = hashlib.sha256(keep.numpy().tobytes()).hexdigest()
    floor = 0 if exp else 10
    if args.trial:
        parent = autotune.folder(args.parent, args.smoke, bool(args.agent_choice))
        source = torch.load(parent / "best.pth", map_location="cpu", weights_only=True)
        scores = autotune.best(parent)
        if (source["epoch"] != scores["epoch"] or not source["config"].get("transfer")
                or any(source["config"][k] != config[k] for k in ("labels", "fingerprint", "n"))):
            raise ValueError("Mismatched trial parent")
        config.update(parent=args.parent, parent_scores=scores, trial=args.trial)
        model.load_state_dict(source["model"])
        print("Trial", args.trial, "parent", parent, scores)
        del source
    if args.refine:
        schedule = transfer.plateau(optimizer, exp)
        source = torch.load(refine_source / "best.pth", map_location="cpu", weights_only=True)
        if source["config"] != dict(config, transfer=original):
            raise ValueError("Expected matching transfer checkpoint, labels and image inventory")
        records = json.loads((refine_source / "metrics.json").read_text())
        top = max(records, key=lambda row: row["macro_ap"])
        start = source["epoch"]
        if start != top["epoch"] or [r["epoch"] for r in records] != list(range(1, len(records)+1)):
            raise ValueError("Transfer history and best checkpoint disagree")
        if args.smoke:
            end = config["epochs"] = start + 2
        config.update(parent_epoch=start, parent_ap=top["macro_ap"])
        if not last.exists():
            model.load_state_dict(source["model"])
            history = records[:start]
            schedule.step(top["macro_ap"])
            if not args.check:
                save(dict(source, config=config), out / "best.pth")
        print("Refine from", refine_source, "epoch", start, "AP", top["macro_ap"], "output", out)
        del source
    if args.extend and not last.exists():
        source = torch.load(cache_dir / "last.pth", map_location="cpu", weights_only=True)
        if (source["config"] != dict(config, epochs=10)
                or [h["epoch"] for h in source["history"]] != list(range(1, 11))):
            raise ValueError("A matching completed 10-epoch run is required")
        history = source["history"]
        model.load_state_dict(source["model"])
        optimizer.load_state_dict(source["optimizer"])
        for group in optimizer.param_groups:
            group["lr"] = group["initial_lr"] = 5e-5
        schedule = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=20, eta_min=1e-6)
        previous = torch.load(cache_dir / "best.pth", map_location="cpu", weights_only=True)
        if (previous["config"] != source["config"]
                or previous["epoch"] != max(history, key=lambda h: h["macro_ap"])["epoch"]):
            raise ValueError("Unexpected best checkpoint")
        if not args.check:
            save(previous, out / "best.pth")
        del source, previous
        print("Restored model and AdamW from epoch 10. New cosine schedule for epochs 11-30.")
    elif last.exists():
        state = torch.load(last, map_location="cpu", weights_only=True)
        if state["config"] != config:
            raise ValueError("Run configuration or dataset changed. Preserve previous run separately.")
        model.load_state_dict(state["model"])
        optimizer.load_state_dict(state["optimizer"])
        schedule.load_state_dict(state["schedule"])
        history = state["history"]
        del state
        print("Restored through epoch", len(history))
    if args.check:
        print("Check only. Completed epochs:", len(history), "next LR:", optimizer.param_groups[0]["lr"])
        return
    if (args.extend or exp) and history and should_stop(history, patience, floor):
        print("Early stop already reached. See", out)
        return
    if len(history) == end:
        print("Already complete. See", out)
        return
    if not args.augment:
        x = cache(paths, key, cache_dir, size)
    dataset = TensorDataset(x[:n], y[:n])
    if args.augment:
        (out / "quality.json").write_text(json.dumps(quality, indent=2))
        dataset = torch.utils.data.Subset(dataset, keep.tolist())
    valid = DataLoader(TensorDataset(x[n:], y[n:]), batch_size=args.batch, pin_memory=True)
    best = max((h["macro_ap"] for h in history), default=-1)
    for epoch in range(len(history)+1, end+1):
        torch.manual_seed(SEED + epoch)
        ids, effective, weights = plan(train_y, SEED + epoch, fraction)
        draws = len(ids)
        train = DataLoader(dataset, sampler=ids.tolist(), batch_size=args.batch, pin_memory=True)
        loss_fn = transfer.AsymmetricLoss(exp) if exp else nn.BCEWithLogitsLoss(pos_weight=weights.to(DEVICE))
        print(f"Train: {len(dataset)} unique images, {draws} draws, {len(train)} batches")
        initial = model.classifier.weight.detach().clone()
        torch.cuda.reset_peak_memory_stats()
        start = time.monotonic()
        size = draws + len(valid.dataset)
        previous = history[-1]["seconds"] if history else None
        lr = optimizer.param_groups[0]["lr"]
        model.train()
        total = 0.
        seen = 0
        with Stage("Train", draws, epoch, end, 0, size, previous) as bar:
            for step, (batch, target) in enumerate(train, 1):
                optimizer.zero_grad(set_to_none=True)
                features = prepare(batch, True)
                if args.augment:
                    features = augmentation.enhance(features)
                if normalize:
                    features = normalize(features)
                with torch.autocast("cuda", dtype=torch.bfloat16):
                    logits = model(features)
                    loss = loss_fn(logits, target.to(DEVICE, non_blocking=True))
                if not torch.isfinite(loss):
                    raise RuntimeError("Non-finite loss")
                loss.backward()
                nn.utils.clip_grad_norm_(model.parameters(), 5, error_if_nonfinite=True)
                optimizer.step()
                current = loss.item()
                total += current * len(batch)
                seen += len(batch)
                bar.update(seen, f"Batch {step}/{len(train)} | loss {current:.4f} | avg {total/seen:.4f} | LR {lr:.2e}")
        if seen != draws or torch.equal(initial, model.classifier.weight):
            raise RuntimeError("Incomplete epoch or no updates")
        with Stage("Validation", len(valid.dataset), epoch, end, draws, size, previous) as bar:
            report = validate(model, valid, LABELS, bar, normalize)
        if not math.isfinite(report["macro_ap"]):
            raise RuntimeError("Invalid validation metrics")
        report.update(epoch=epoch, batch=args.batch, lr=optimizer.param_groups[0]["lr"],
                      draws=draws, train_positives=counts.int().tolist(),
                      sampled_positives=effective.tolist(), pos_weight=None if exp else weights.tolist(),
                      seconds=round(time.monotonic()-start, 2),
                      peak_mib=round(torch.cuda.max_memory_allocated()/2**20))
        report["train_asl" if exp else "train_weighted_bce"] = total/draws
        history.append(report)
        print(f"Epoch {epoch}/{end} | {clock(report['seconds'])} | peak GPU allocation {report['peak_mib']} MiB")
        print(f"{'Train ASL' if exp else 'Train weighted BCE'} {total/draws:.5f} | Val BCE {report['val_bce']:.5f} | LR {lr:.2e}")
        print(f"Macro AUROC {report['macro_auc']:.4f} | Macro AP {report['macro_ap']:.4f} | Best AP {max(best, report['macro_ap']):.4f}")
        print(f"Label accuracy {report['label_accuracy']:.2%} | Exact match {report['exact_match']:.2%}")
        print(f"Macro precision {report['macro_precision']:.2%} | recall {report['macro_recall']:.2%} | F1 {report['macro_f1']:.2%}")
        if args.refine:
            schedule.step(report["macro_ap"])
            print("Next LR", optimizer.param_groups[0]["lr"], "plateau count", schedule.num_bad_epochs)
        else:
            schedule.step()
        if report["macro_ap"] > best:
            best = report["macro_ap"]
            save(dict(model=model.state_dict(), config=config, epoch=epoch), out / "best.pth")
        save(dict(model=model.state_dict(), config=config, optimizer=optimizer.state_dict(),
                  schedule=schedule.state_dict(), history=history), last)
        (out / "metrics.json").write_text(json.dumps(history, indent=2, allow_nan=False))
        print(f"Saved last.pth | best epoch {max(history, key=lambda h: h['macro_ap'])['epoch']} | remaining ~{clock((end-epoch)*report['seconds'])}")
        if (args.extend or exp) and history and should_stop(history, patience, floor):
            print(f"Early stop: no macro AP improvement for {patience} epochs.")
            break
        if args.smoke or (args.trial and (out.parent / "STOP").exists()):
            break
    print("Saved", out)


if __name__ == "__main__":
    main()
