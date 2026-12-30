"""Run the two single-worker paths against the saved experiment."""
import json
from pathlib import Path
from O01.controller import run

if __name__ == "__main__":
    source = Path(__file__).resolve().parents[1] / "A01/snapshot.json"
    data = json.loads(source.read_bytes())
    rows = {key: run(data, key) for key in ("status", "ranking", "unknown")}
    print({key: row["status"] for key, row in rows.items()})
    Path(__file__).with_name("routes.json").write_text(
        json.dumps(rows, indent=2) + "\n", encoding="utf8")
