from typing import Literal
from mcp.server.fastmcp import FastMCP
from audit_nih import audit

app = FastMCP("XRayAI")


@app.tool()
def get_split_summary(split: Literal["train", "validation"]) -> dict[str, int]:
    """Read image count and global patient overlap. No records or model updates."""
    try:
        stats = audit()
        return {"images": stats[split], "global_patient_overlap": stats["patient_overlap"]}
    except Exception:
        raise ValueError("Check local NIH metadata and split lists") from None


@app.resource("xray://dataset/guide")
def guide() -> str:
    return "NIH ChestX-ray14. Counts are images. Overlap counts patients."


@app.prompt()
def review() -> str:
    return "Report validation image count and flag any patient overlap."


if __name__ == "__main__":
    app.run(transport="stdio")
