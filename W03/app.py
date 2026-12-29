"""XRayAI local CLI, one sanitized line per task."""
import argparse
import hashlib
import json
import sqlite3
import subprocess
import sys
import time
from uuid import uuid4

from W01.router import ROOT, validate
from W02.evaluate import execute

HOME = ROOT / "data/workflow"
DEADLINE = 60


def worker(text, dual):
    return execute(text, dual)


def dispatch(text, dual=False, replay=False, home=HOME, timeout=DEADLINE):
    home.mkdir(parents=True, exist_ok=True)
    if (home / "STOP").exists():
        return dict(status="disabled")
    started = time.monotonic()
    key = hashlib.sha256(json.dumps(["local-v1",dual,text]).encode()).hexdigest()
    db = sqlite3.connect(home / "runs.sqlite")
    try:
        db.execute("CREATE TABLE IF NOT EXISTS runs (id TEXT PRIMARY KEY, report TEXT)")
        db.execute("BEGIN IMMEDIATE")
        old = db.execute("SELECT report FROM runs WHERE id=?", (key,)).fetchone()
        if old:
            prev = json.loads(old[0])
            if not replay or prev["status"] != "dead_letter":
                return prev
        row = dict(id=key, trace=uuid4().hex, mode="dual" if dual else "single",
                   created=time.time(), status="dead_letter")
        try:
            validate(text)
            if (home / "STOP").exists():
                return dict(status="disabled")
            left = timeout - (time.monotonic()-started)
            if left <= 0:
                raise subprocess.TimeoutExpired("workflow",timeout)
            proc = subprocess.run([sys.executable,"-B","-m","W03.app","--worker"],
                                  input=json.dumps([text,dual]), text=True, capture_output=True,
                                  cwd=ROOT, check=True, timeout=left)
            output = json.loads(proc.stdout)
            row.update(output)
            if output["result"].get("reason") != "invalid_stage":
                row["status"] = "review" if output["result"]["route"]=="ESCALATE" else "done"
        except subprocess.TimeoutExpired:
            row["error"] = "deadline"
        except subprocess.CalledProcessError:
            row["error"] = "worker_failed"
        except ValueError:
            row["error"] = "invalid_input_or_output"
        row["ms"] = round((time.monotonic()-started)*1000)
        db.execute("INSERT OR REPLACE INTO runs VALUES (?,?)",(key,json.dumps(row)))
        db.commit()
        return row
    finally:
        db.close()


def report(home=HOME):
    if not (home/"runs.sqlite").exists():
        return []
    db = sqlite3.connect(home/"runs.sqlite")
    try:
        return [json.loads(value) for value, in db.execute("SELECT report FROM runs")]
    finally:
        db.close()


if __name__ == "__main__":
    if sys.argv[1:] == ["--worker"]:
        print(json.dumps(worker(*json.load(sys.stdin))))
    else:
        cli = argparse.ArgumentParser()
        cli.add_argument("--dual",action="store_true")
        cli.add_argument("--replay",action="store_true")
        cli.add_argument("--report",action="store_true")
        args = cli.parse_args()
        result = report() if args.report else dispatch(input(),args.dual,args.replay)
        print(json.dumps(result,indent=2))
