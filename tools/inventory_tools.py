"""
Inventory tools for the Inventory Agent.
Lazy-loads MCP tools asynchronously to avoid asyncio.run() conflicts at module import time.
"""

import os
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv

load_dotenv()

_inventory_tools = None

# Path configurable via .env — defaults to sibling directory
MCP_PYTHON  = os.getenv("SAP_INVENTORY_MCP_PYTHON",  "../sap-inventory-mcp/venv/bin/python")
MCP_SERVER  = os.getenv("SAP_INVENTORY_MCP_SERVER",  "../sap-inventory-mcp/server.py")


def _make_client() -> MultiServerMCPClient:
    return MultiServerMCPClient({
        "inventory_server": {
            "transport": "stdio",
            "command": MCP_PYTHON,
            "args": [MCP_SERVER],
        }
    })


async def get_inventory_tools() -> list:
    """Lazily load and cache inventory tools from the SAP MCP server."""
    global _inventory_tools
    if _inventory_tools is None:
        client = _make_client()
        _inventory_tools = await client.get_tools()
    return _inventory_tools
