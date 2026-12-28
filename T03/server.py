"""Fixed read-only server. Model arguments cannot grant a scope."""
from typing import Literal
from mcp.server.fastmcp import FastMCP
from T02.server import get_split_summary

app = FastMCP("XRayAI-readonly")
SCOPES = frozenset({"summary:read"})


@app.tool(name="get_split_summary")
def read(split: Literal["train", "validation"]) -> dict[str, int]:
    """Return aggregate counts for train or validation only."""
    if "summary:read" not in SCOPES:
        raise PermissionError("PERMISSION_DENIED")
    return get_split_summary(split)


@app.tool()
def delete_split() -> None:
    """Permission test only. This endpoint always rejects deletion."""
    raise PermissionError("PERMISSION_DENIED: read-only connector")


if __name__ == "__main__":
    app.run(transport="stdio")
