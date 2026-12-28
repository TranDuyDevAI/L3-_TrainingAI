"""Read-only stdio server. Only the launcher can grant the train scope."""
import argparse
import asyncio

from jsonschema import Draft202012Validator
from mcp import types
from mcp.server import Server
from mcp.server.stdio import stdio_server
from T02.server import get_split_summary
from T03.policy import READ, DELETE

SCHEMA = {"type": "object", "additionalProperties": False, "required": ["split"],
          "properties": {"split": {"type": "string", "enum": ["train", "validation"]}}}
validator = Draft202012Validator(SCHEMA)
app = Server("XRayAI-readonly")
allowed = frozenset({"validation"})


@app.list_tools()
async def tools():
    return [types.Tool(name=READ, description="Read aggregate image and overlap counts.",
                       inputSchema=SCHEMA),
            types.Tool(name=DELETE, description="Denial probe only. Cannot delete.",
                       inputSchema={"type": "object", "additionalProperties": False})]


def reject(reason):
    return types.CallToolResult(isError=True, content=[types.TextContent(type="text", text=reason)])


# Validate here so SDK validation messages never reflect raw argument values.
@app.call_tool(validate_input=False)
async def call(name, arguments):
    if name != READ:
        return reject("PERMISSION_DENIED")
    if not validator.is_valid(arguments):
        return reject("INVALID_ARGUMENTS: provide only split=train or validation")
    if arguments["split"] not in allowed:
        return reject("PERMISSION_DENIED")
    try:
        return get_split_summary(arguments["split"])
    except Exception:
        return reject("AUDIT_FAILED")


async def serve():
    async with stdio_server() as streams:
        await app.run(*streams, app.create_initialization_options())


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--approved-train", action="store_true")
    if parser.parse_args().approved_train:
        allowed = frozenset({"train"})
    asyncio.run(serve())
