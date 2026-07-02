"""
The MCP way: connect to the server, DISCOVER its tools + schemas at runtime,
then call the tool we found — nothing about the tool is hardcoded here.

This is the difference from an API client, made concrete.
"""

import asyncio
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

# Use the same interpreter running this client, so the server gets the same env.
server = StdioServerParameters(command=sys.executable, args=["server.py"])


async def main():
    async with stdio_client(server) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()

            # --- DISCOVERY: the client did not know this tool existed until now ---
            listed = await session.list_tools()
            print("Discovered tools (the client hardcoded none of these):")
            for t in listed.tools:
                print(f"  • {t.name} — {t.description}")
                print(f"    input schema: {t.inputSchema.get('properties', {})}")

            # --- CALL: pick the discovered tool and invoke it ---
            tool_name = listed.tools[0].name
            print(f"\nCalling discovered tool '{tool_name}' with topic='cancellation'...")
            result = await session.call_tool(tool_name, {"topic": "cancellation"})
            print("Result:", result.content[0].text)


if __name__ == "__main__":
    asyncio.run(main())
