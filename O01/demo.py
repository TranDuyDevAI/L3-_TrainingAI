"""First exercise simple routes, then delegate one composite review."""
import json
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

from O01.controller import run
from O02.budget import MODEL


if __name__ == "__main__":
    source = "A01/snapshot.json"
    data = json.loads((Path(__file__).resolve().parents[1] / source).read_bytes())
    rows = {}
    for step, route in enumerate(("status", "ranking", "unknown", "review"), 1):
        started = datetime.now(timezone.utc).isoformat()
        row = run(data, route)
        rows[route] = dict(step=step, trace_id=uuid4().hex, started_utc=started,
                           source=source, model=MODEL, **row)
        print(step, route, row["status"], row.get("summary"), row["budget"]["charged_tokens"])
    Path(__file__).with_name("routes.json").write_text(
        json.dumps(rows, indent=2) + "\n", encoding="utf8")
    if any(row["status"] != ("escalate" if key == "unknown" else "verified")
           for key, row in rows.items()):
        raise SystemExit("Unexpected route outcome. Inspect routes.json.")
