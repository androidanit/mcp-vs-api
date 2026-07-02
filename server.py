"""
A minimal MCP server — exposes ONE tool over the Model Context Protocol.

The point: an MCP client can discover this tool and its schema at runtime,
without anyone hardcoding the call. Run via client.py (it launches this over stdio).
"""

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("policy-server")

# The same "knowledge base" the API-way script uses — so the contrast is apples-to-apples.
POLICIES = {
    "cancellation": "Cancellation requires at least 14 days notice before the next billing date.",
    "refunds": "Refunds are available within 30 days of purchase for annual plans; monthly plans are non-refundable once the cycle starts.",
    "downgrades": "Downgrades take effect at the start of the next billing cycle; no partial refunds.",
}


@mcp.tool()
def lookup_policy(topic: str) -> str:
    """Look up the company policy for a topic. Valid topics: cancellation, refunds, downgrades."""
    return POLICIES.get(topic.lower().strip(), "No policy found for that topic.")


if __name__ == "__main__":
    mcp.run()  # stdio transport
