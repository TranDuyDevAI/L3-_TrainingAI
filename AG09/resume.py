"""Each effect and its checkpoint share a local SQLite transaction."""
import json
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from AG06.planner import run

STEPS = ("investigate", "publish_report", "record_review")


def execute(path, run_id, pause_after=None, fail_before_commit=None):
    if not isinstance(run_id, str) or not run_id.strip():
        raise ValueError("run_id required")
    events = []
    with closing(sqlite3.connect(path, timeout=10)) as db:
        for table in ("checkpoints", "effects"):
            db.execute(f"""CREATE TABLE IF NOT EXISTS {table}(
                run_id TEXT, step TEXT, payload TEXT NOT NULL, PRIMARY KEY(run_id, step))""")
        for step in STEPS:
            key = (run_id, step)
            with db:
                db.execute("BEGIN IMMEDIATE")
                saved = db.execute("SELECT payload FROM checkpoints WHERE run_id=? AND step=?", key).fetchone()
                if saved:
                    state = json.loads(saved[0])
                    events.append([step, "skipped"])
                    continue
                if step == "investigate":
                    result = run()
                    if result["status"] != "done":
                        raise ValueError("unverified evidence")
                    state = {"improved": result["facts"]["compare"]}
                else:
                    if step == "publish_report":
                        state["report"] = "review_candidate" if state["improved"] else "retain_incumbent"
                    else:
                        state["audit"] = "report_created"
                    db.execute("INSERT INTO effects VALUES (?,?,?)", (*key, json.dumps(state)))
                if step == fail_before_commit:
                    raise RuntimeError("simulated interruption before checkpoint")
                db.execute("INSERT INTO checkpoints VALUES (?,?,?)", (*key, json.dumps(state)))
            events.append([step, "committed"])
            if step == pause_after:
                break
        def keys(table):
            return [r[0] for r in db.execute(
                f"SELECT step FROM {table} WHERE run_id=? ORDER BY rowid", (run_id,))]
        checkpoints = keys("checkpoints")
        return dict(run_id=run_id, status="done" if checkpoints == list(STEPS) else "paused",
                    events=events, state=state, checkpoints=checkpoints, effects=keys("effects"))


def demo():
    with TemporaryDirectory() as tmp:
        db = Path(tmp) / "runs.db"
        key = "AUTO_320-demo"
        first = execute(db, key, pause_after="publish_report")
        resumed = execute(db, key)
        replay = execute(db, key)
        return dict(first=first, resumed=resumed, replay=replay)


if __name__ == "__main__":
    Path(__file__).with_name("trace.json").write_text(json.dumps(demo(), indent=2) + "\n")
