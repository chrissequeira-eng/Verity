"""Quick check of the MCP tools without starting a server (in-memory client).

    uv run python scripts/try_mcp.py
"""

import asyncio

from fastmcp import Client # type: ignore

from verity.Mcp.server import mcp


async def main() -> None:
    async with Client(mcp) as client:
        tools = await client.list_tools()
        print("Tools:", [tool.name for tool in tools])

        result = await client.call_tool("search_documents", {"query": "annual leave", "k": 2})
        for chunk in (result.structured_content or {}).get("result", []):
            preview = " ".join(chunk["text"].split())[:80]
            print(f"  {chunk['chunk_id']}  distance={chunk['distance']:.3f}  {preview}...")


if __name__ == "__main__":
    asyncio.run(main())
