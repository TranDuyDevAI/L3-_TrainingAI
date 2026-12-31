"""Host binds an authenticated numeric user ID before exposing tools."""
import json
import sqlite3
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory


def bind(path, user_id):
    if type(user_id) is not int or not 0 < user_id < 2**63:
        raise ValueError("expected internal user id")
    with closing(sqlite3.connect(path)) as db:
        db.execute("""CREATE TABLE IF NOT EXISTS preferences(
            user_id INTEGER PRIMARY KEY, view TEXT NOT NULL CHECK(view IN ('summary','trials')),
            source TEXT NOT NULL, updated_utc TEXT NOT NULL)""")

    def invoke(tool, args):
        if type(args) is not dict:
            raise ValueError("expected object")
        if tool == "get_view" and not args:
            with closing(sqlite3.connect(path)) as db:
                db.row_factory = sqlite3.Row
                row = db.execute("SELECT view,source,updated_utc FROM preferences WHERE user_id=?",
                                 (user_id,)).fetchone()
                return dict(row) if row else None
        if (tool != "set_view" or set(args) != {"view"} or type(args["view"]) is not str
                or args["view"] not in ("summary", "trials")):
            raise ValueError("only summary or trials view allowed")
        stamp = datetime.now(timezone.utc).isoformat()
        with closing(sqlite3.connect(path)) as db, db:
            db.execute("""INSERT INTO preferences VALUES (?,?,?,?)
                ON CONFLICT(user_id) DO UPDATE SET view=excluded.view,
                source=excluded.source, updated_utc=excluded.updated_utc""",
                (user_id, args["view"], "XRayAI/report-settings", stamp))
        return {"view": args["view"], "updated_utc": stamp}

    return invoke


def demo():
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "memory.db"
        a, b = bind(path, 101), bind(path, 102)
        a("set_view", {"view": "summary"})
        before = a("get_view", {})
        other = b("get_view", {})
        a("set_view", {"view": "trials"})
        rejected = 0
        for args in [{"view": "summary", "user_id": 102}, {"view": "fake_secret"},
                     {"view": "summary", "token": "placeholder"}]:
            try:
                a("set_view", args)
            except ValueError:
                rejected += 1
        with closing(sqlite3.connect(path)) as db:
            count = db.execute("SELECT count(*) FROM preferences").fetchone()[0]
        return dict(before=before, reopened=bind(path, 101)("get_view", {}),
                    other_user=other, rows=count, rejected=rejected)


if __name__ == "__main__":
    Path(__file__).with_name("evidence.json").write_text(json.dumps(demo(), indent=2) + "\n")
    # CLI demonstrates the tools without keeping a production database.
