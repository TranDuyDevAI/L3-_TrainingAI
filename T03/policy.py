"""Host policy. Confirmation comes from the operator, outside model arguments."""
READ = "get_split_summary"
DELETE = "delete_split"
RULES = {(READ, "validation"): "allow", (READ, "train"): "ask"}


async def invoke(session, name, args, *, confirm=lambda: False):
    decision = "deny"
    if (isinstance(name, str) and isinstance(args, dict) and set(args) == {"split"}
            and isinstance(args["split"], str)):
        decision = RULES.get((name, args["split"]), "deny")
    label = name if name in (READ, DELETE) else "unknown"
    event = dict(layer="host", tool=label, decision=decision, calls=0, is_error=True)
    if decision == "deny" or (decision == "ask" and confirm() is not True):
        return dict(event, reason="PERMISSION_DENIED")
    response = await session.call_tool(READ, args)
    event.update(calls=1, is_error=response.isError)
    return event
