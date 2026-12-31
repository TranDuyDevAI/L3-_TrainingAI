"""Build Claude Messages requests and execute a task-scoped set of local tools."""
import json
import sqlite3
from contextlib import closing
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from jsonschema import Draft202012Validator

SOURCE = Path(__file__).resolve().parents[1] / "A01/snapshot.json"
RUN = "AUTO_320"
TRIALS = json.loads(SOURCE.read_bytes())["trials"]
IDS = [f"{RUN}-trial-{i}" for i in range(1, len(TRIALS)+1)]


def tool(name, description, fields):
    return dict(name=name, description=description, strict=True,
                input_schema=dict(type="object", properties=fields,
                                  required=list(fields), additionalProperties=False))


ID = dict(type="string", enum=IDS)
TOOLS = {
    "list_trials": tool("list_trials", "List AUTO_320 trials two per page. Start at page 1.",
                        {"page": dict(type="integer", enum=[1, 2])}),
    "get_trial": tool("get_trial", "Read Macro AP for one known AUTO_320 trial ID.",
                      {"trial_id": ID}),
    "bookmark_trial": tool("bookmark_trial", "Save one local bookmark. Reuse the same key on retry.",
                           {"trial_id": ID, "idempotency_key": dict(type="string")}),
}
SCOPES = {"inspect": ("list_trials", "get_trial"), "bookmark": ("bookmark_trial",), "chat": ()}


def payload(model, messages, task, enabled=True):
    names = SCOPES[task]
    result = dict(model=model, max_tokens=512, messages=messages)
    if names:
        result.update(tools=[TOOLS[name] for name in names],
                      tool_choice={"type": "auto" if enabled else "none"})
    return result


def bookmark(db, args):
    key = args["idempotency_key"]
    if not key.strip() or len(key) > 80:
        return True, "Supply a nonblank idempotency_key of at most 80 characters."
    with closing(sqlite3.connect(db)) as conn, conn:
        conn.execute("CREATE TABLE IF NOT EXISTS marks (k TEXT PRIMARY KEY, trial TEXT NOT NULL)")
        conn.execute("INSERT INTO marks VALUES (?, ?) ON CONFLICT(k) DO NOTHING",
                     (key, args["trial_id"]))
        saved = conn.execute("SELECT trial FROM marks WHERE k=?", (key,)).fetchone()[0]
        if saved != args["trial_id"]:
            return True, "Key already used for another trial. Use a new key for a new intent."
        return False, {"bookmarked": saved}


def execute(block, allowed, db):
    name, args = block.get("name"), block.get("input")
    if name not in allowed or name not in TOOLS:
        return True, "Tool unavailable for this task. Use only the advertised tools or ask the user."
    if not Draft202012Validator(TOOLS[name]["input_schema"]).is_valid(args):
        return True, "Check required fields and allowed values in the tool schema. Remove extra fields."
    if name == "list_trials":
        start = (int(args["page"])-1)*2
        return False, dict(ids=IDS[start:start+2], next_page=2 if start+2 < len(IDS) else None)
    if name == "get_trial":
        index = IDS.index(args["trial_id"])
        return False, dict(trial_id=IDS[index], macro_ap=TRIALS[index])
    return bookmark(db, args)


def follow_up(request, assistant, task, db):
    if assistant["role"] != "assistant":
        raise ValueError("Expected assistant message")
    calls = [b for b in assistant["content"] if b["type"] == "tool_use"]
    ids = [b.get("id") for b in calls]
    if not ids or any(not isinstance(i, str) or not i.strip() for i in ids) or len(set(ids)) != len(ids):
        raise ValueError("Expected distinct non-empty call IDs")
    enabled = request.get("tool_choice") == {"type": "auto"}
    advertised = {t["name"] for t in request.get("tools", [])}
    allowed = advertised.intersection(SCOPES[task]) if enabled else set()

    def respond(block):
        try:
            error, value = execute(block, allowed, db)
            text = value if error else json.dumps(value)
        except Exception:
            error, text = True, "Tool failed. Check local storage and retry with the same request key."
        return dict(type="tool_result", tool_use_id=block["id"], is_error=error, content=text)

    with ThreadPoolExecutor(max_workers=1 if task == "bookmark" else 2) as pool:
        results = list(pool.map(respond, calls))
    messages = request["messages"] + [assistant, dict(role="user", content=results)]
    return dict(request, messages=messages)
