import asyncio
import json
import secrets
import sys
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from T03.policy import invoke, READ, DELETE


async def test_permissions_async():
    marker = secrets.token_hex(16)
    train = {"split": "train"}
    cases = [
        (READ, {"split": "validation"}, False, "allow", 1),
        (READ, train, False, "ask", 0),
        (READ, train, True, "ask", 1),
        (DELETE, {}, True, "deny", 0),
        (READ, dict(train, approved=True, token=marker), True, "deny", 0),
        (READ, {"split": "test"}, True, "deny", 0),
        (marker, {}, True, "deny", 0),
    ]
    params = StdioServerParameters(command=sys.executable, args=["-B", "-m", "T03.server"])
    async with stdio_client(params) as streams, ClientSession(*streams) as session:
        await session.initialize()
        from unittest.mock import patch
        with patch.object(session, "call_tool", wraps=session.call_tool) as spy:
            for name, args, consent, decision, count in cases:
                spy.reset_mock()
                event = await invoke(session, name, args, confirm=lambda: consent)
                assert spy.await_count == count == event["calls"]
                assert event["decision"] == decision and event["is_error"] == (count == 0)
                line = json.dumps(event)
                assert marker not in line
                print(line)
            spy.reset_mock()
            result = await session.call_tool(DELETE, {})
            assert result.isError and "PERMISSION_DENIED" in result.content[0].text
            assert spy.await_count == 1
            print(json.dumps(dict(layer="server", tool=DELETE, calls=1, is_error=True,
                                  reason="PERMISSION_DENIED", retries=0)))


if __name__ == "__main__":
    asyncio.run(test_permissions_async())
