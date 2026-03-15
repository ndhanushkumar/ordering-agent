"""
Inventory tools for the Inventory Agent.
Lazy-loads MCP tools asynchronously to avoid asyncio.run() conflicts at module import time.
"""

from langchain_mcp_adapters.client import MultiServerMCPClient

_inventory_tools = None  # lazy cache


def _make_client() -> MultiServerMCPClient:
    return MultiServerMCPClient(
        {
            "inventory_server": {
                "transport": "stdio",
                "command": "/Users/dhanush/Downloads/Dev_Projects/sap-inventory-mcp/venv/bin/python",
                "args": ["/Users/dhanush/Downloads/Dev_Projects/sap-inventory-mcp/server.py"],
            }
        }
    )


async def get_inventory_tools() -> list:
    """Lazily load and cache inventory tools from the SAP MCP server."""
    global _inventory_tools
    if _inventory_tools is None:
        client = _make_client()
        _inventory_tools = await client.get_tools()
    return _inventory_tools
