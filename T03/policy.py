"""Trusted host launches a separate train-only process after operator consent."""
import sys
from contextlib import asynccontextmanager
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

READ = "get_split_summary"
DELETE = "delete_split"
RULES = {(READ, "validation"): "allow", (READ, "train"): "ask"}


@asynccontextmanager
async def connect(*, approved_train=False):
    args = ["-B", "-m", "T03.server"]
    if approved_train:
        args.append("--approved-train")
    params = StdioServerParameters(command=sys.executable, args=args)
    async with stdio_client(params) as streams, ClientSession(*streams) as session:
        await session.initialize()
        yield session


async def invoke(session, name, args, *, confirm=lambda: False):
    decision = "deny"
    if (isinstance(name, str) and isinstance(args, dict) and set(args) == {"split"}
            and isinstance(args["split"], str)):
        decision = RULES.get((name, args["split"]), "deny")
    label = name if name in (READ, DELETE) else "unknown"
    event = dict(layer="host", tool=label, decision=decision, calls=0, is_error=True)
    if decision == "deny" or (decision == "ask" and confirm() is not True):
        return dict(event, reason="PERMISSION_DENIED")
    if decision == "ask":
        async with connect(approved_train=True) as temporary:
            response = await temporary.call_tool(READ, {"split": "train"})
    else:
        response = await session.call_tool(READ, {"split": "validation"})
    event.update(calls=1, is_error=response.isError)
    if not response.isError:
        event["images"] = response.structuredContent["images"]
    return event
