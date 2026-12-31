import json
import sqlite3
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from AG03.host import IDS, payload, follow_up


def proposal(*calls):
    return dict(role="assistant", content=[
        dict(type="tool_use", id=key, name=name, input=args) for key, name, args in calls])


def demo(db):
    model = "claude-opus-5-5"
    messages = [dict(role="user", content="List trials and check trial 3.")]
    read = payload(model, messages, "inspect")
    batch = proposal(("toolu_page", "list_trials", {"page": 1}),
                     ("toolu_ap", "get_trial", {"trial_id": IDS[2]}),
                     ("toolu_bad", "list_trials", {"page": 99}))
    combined = follow_up(read, batch, "inspect", db)
    write = payload(model, [dict(role="user", content="Bookmark trial 3.")], "bookmark")
    args = dict(trial_id=IDS[2], idempotency_key="demo-bookmark-003")
    attempts = []
    for index, trial in enumerate([IDS[2], IDS[2], IDS[0]]):
        message = proposal((f"toolu_save_{index}", "bookmark_trial", dict(args, trial_id=trial)))
        attempts.append(follow_up(write, message, "bookmark", db)["messages"][-2:])
    with closing(sqlite3.connect(db)) as conn, conn:
        count = conn.execute("SELECT COUNT(*) FROM marks").fetchone()[0]
    return dict(source="Simulated assistant messages, actual Python tools, temporary SQLite. No Claude API call.",
                next_request=combined, write_request=write, write_attempts=attempts, rows=count,
                disabled=payload("claude-sonnet-5-5", messages, "inspect", enabled=False))


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        result = demo(Path(tmp)/"demo.sqlite")
    Path(__file__).with_name("trace.json").write_text(json.dumps(result, indent=2)+"\n", encoding="utf8")
