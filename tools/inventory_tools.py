"""
Inventory tools for the Inventory Agent.
Lazy-loads MCP tools asynchronously to avoid asyncio.run() conflicts at module import time.
"""

import os
from pathlib import Path
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv

load_dotenv()

_inventory_tools = None

# Resolve sibling directory relative to THIS file's location
_THIS_DIR = Path(__file__).resolve().parent.parent.parent  # ordering-agent/../ = parent dir
_DEFAULT_PYTHON = str(_THIS_DIR / "sap-inventory-mcp" / "venv" / "bin" / "python")
_DEFAULT_SERVER = str(_THIS_DIR / "sap-inventory-mcp" / "server.py")

MCP_PYTHON = os.getenv("SAP_INVENTORY_MCP_PYTHON", _DEFAULT_PYTHON)
MCP_SERVER = os.getenv("SAP_INVENTORY_MCP_SERVER", _DEFAULT_SERVER)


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
