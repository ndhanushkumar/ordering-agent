import os
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv

load_dotenv()

_cart_tools = None

MCP_PYTHON = os.getenv("SHOPPING_CART_MCP_PYTHON", "../shopping-cart-mcp/venv/bin/python")
MCP_SERVER = os.getenv("SHOPPING_CART_MCP_SERVER", "../shopping-cart-mcp/server.py")


def _make_client() -> MultiServerMCPClient:
    return MultiServerMCPClient({
        "shopping_cart_server": {
            "transport": "stdio",
            "command": MCP_PYTHON,
            "args": [MCP_SERVER],
        }
    })


async def get_cart_tools():
    global _cart_tools
    if _cart_tools is None:
        _cart_tools = await _make_client().get_tools()
    return _cart_tools
