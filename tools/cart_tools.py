import os
from pathlib import Path
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv

load_dotenv()

_cart_tools = None

_THIS_DIR = Path(__file__).resolve().parent.parent.parent
_DEFAULT_PYTHON = str(_THIS_DIR / "shopping-cart-mcp" / "venv" / "bin" / "python")
_DEFAULT_SERVER = str(_THIS_DIR / "shopping-cart-mcp" / "server.py")

MCP_PYTHON = os.getenv("SHOPPING_CART_MCP_PYTHON", _DEFAULT_PYTHON)
MCP_SERVER = os.getenv("SHOPPING_CART_MCP_SERVER", _DEFAULT_SERVER)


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
