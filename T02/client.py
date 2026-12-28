import asyncio
import sys
from contextlib import asynccontextmanager
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


@asynccontextmanager
async def connect():
    params = StdioServerParameters(command=sys.executable, args=["-B", "-m", "T02.server"],
                                   cwd=str(Path(__file__).resolve().parents[1]))
    async with stdio_client(params) as streams, ClientSession(*streams) as session:
        init = await session.initialize()
        print("initialize", init.serverInfo.name, init.protocolVersion, "stdio")
        yield session


async def demo():
    async with connect() as session:
        tools = await session.list_tools()
        print("tools/list", [t.name for t in tools.tools])
        resource = await session.read_resource("xray://dataset/guide")
        print("resources/read", resource.contents[0].text)
        prompt = await session.get_prompt("review")
        print("prompts/get", prompt.messages[0].content.text)
        result = await session.call_tool("get_split_summary", {"split": "validation"})
        print("tools/call get_split_summary(validation)", "isError =", result.isError)
        print(result.structuredContent)
        assert not result.isError and result.structuredContent == {
            "images": 8824, "global_patient_overlap": 0}


if __name__ == "__main__":
    asyncio.run(demo())
