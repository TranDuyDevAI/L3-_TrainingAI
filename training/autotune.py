"""Bounded validation-driven search. Never reads test predictions."""
import argparse
import json
import math
import os
from pathlib import Path
import subprocess
import sys
from datetime import datetime

ROOT = Path(__file__).resolve().parents[1]
# LR, oversampling, weight decay. Each trial starts from the best available model.
TRIALS = [(1e-5, .05, .001), (3e-5, 0., .01), (5e-6, .10, .01),
          (1.5e-5, .10, .005), (8e-6, 0., .005), (3e-6, .05, .01)]
DELTA = .001
LIMIT = 3


def folder(i, smoke=False):
    if i == 0:
        return ROOT / "data" / ("refine_smoke" if smoke else "refine320")
    return ROOT / "data" / ("auto_smoke" if smoke else "auto320") / f"trial{i}"


def best(path):
    rows = json.loads((path / "metrics.json").read_text())
    if not rows or not (path / "best.pth").is_file():
        raise ValueError("Missing checkpoint or metrics")
    for row in rows:
        if not all(math.isfinite(row[k]) and 0 <= row[k] <= 1
                   for k in ("macro_ap", "macro_auc", "macro_f1")):
            raise ValueError("Invalid validation scores")
    row = max(rows, key=lambda r: r["macro_ap"])
    return {k: row[k] for k in ("epoch", "macro_ap", "macro_auc", "macro_f1")}


def select(state, index, scores):
    if scores["macro_ap"] > state["best"]["macro_ap"]:
        state.update(winner=index, best=scores)
    if state["best"]["macro_ap"] >= state["anchor"] + DELTA:
        state.update(anchor=state["best"]["macro_ap"], stale=0)
    else:
        state["stale"] += 1


def run(smoke=False):
    import msvcrt
    out = folder(1, smoke).parent
    out.mkdir(exist_ok=True)
    status = out / "status.json"
    with (out / "lock").open("a+b") as lock:
        lock.seek(0)
        msvcrt.locking(lock.fileno(), msvcrt.LK_NBLCK, 1)
        state = dict(pid=os.getpid(), trials=[], winner=0, stale=0)

        def record(reason):
            state.update(status=reason, updated=datetime.now().isoformat(timespec="seconds"),
                         checkpoint=str(folder(state["winner"], smoke) / "best.pth"))
            tmp = status.with_suffix(".tmp")
            tmp.write_text(json.dumps(state, indent=2, allow_nan=False))
            tmp.replace(status)

        try:
            baseline = best(folder(0, smoke))
            state.update(best=baseline, baseline=baseline, anchor=baseline["macro_ap"])
            for i, params in enumerate(TRIALS[:2] if smoke else TRIALS, 1):
                if (out / "STOP").exists():
                    record("paused")
                    return
                parent = state["winner"]
                state.update(current=i, parent=parent)
                record("running")
                cmd = [sys.executable, "-u", "-B", "training/train_full.py",
                       "--trial", str(i), "--parent", str(parent)]
                with (out / f"trial{i}.log").open("a", encoding="utf8") as log:
                    subprocess.run(cmd + (["--smoke"] if smoke else []), cwd=ROOT,
                                   stdout=log, stderr=subprocess.STDOUT, check=True)
                if (out / "STOP").exists():
                    record("paused")
                    return
                scores = best(folder(i, smoke))
                state["trials"].append(dict(index=i, parent=parent, lr=params[0],
                                            oversampling=params[1], weight_decay=params[2], **scores))
                select(state, i, scores)
                if state["stale"] >= LIMIT:
                    record("plateau")
                    return
            record("budget")
        except Exception as exc:
            state["error"] = str(exc)
            record("failed")
            raise
        finally:
            if not smoke and state.get("status") in ("budget", "plateau", "failed"):
                import ctypes
                msg = f"XRayAI: {state['status']} | Macro AP {state.get('best', {}).get('macro_ap', 0):.2%}"
                ctypes.windll.user32.MessageBoxW(0, msg + chr(10) + str(status), "XRayAI", 0x10040)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--smoke", action="store_true")
    run(parser.parse_args().smoke)
