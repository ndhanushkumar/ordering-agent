"""
Inventory tools for the Inventory Agent.
Lazy-loads MCP tools asynchronously to avoid asyncio.run() conflicts at module import time.
"""

import os
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv

load_dotenv()

_inventory_tools = None

MCP_PYTHON = os.getenv("SAP_INVENTORY_MCP_PYTHON")
MCP_SERVER = os.getenv("SAP_INVENTORY_MCP_SERVER")

if not MCP_PYTHON or not MCP_SERVER:
    raise EnvironmentError(
        "Missing required .env variables:\n"
        "  SAP_INVENTORY_MCP_PYTHON=/path/to/sap-inventory-mcp/venv/bin/python\n"
        "  SAP_INVENTORY_MCP_SERVER=/path/to/sap-inventory-mcp/server.py"
    )


def _make_client() -> MultiServerMCPClient:
    return MultiServerMCPClient({
        "inventory_server": {
            "transport": "stdio",
            "command": MCP_PYTHON,
            "args": [MCP_SERVER],
        }
    })


async def get_inventory_tools() -> list:
    global _inventory_tools
    if _inventory_tools is None:
        _inventory_tools = await _make_client().get_tools()
    return _inventory_tools
