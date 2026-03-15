import os
from pathlib import Path
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv

load_dotenv()

_ordering_tools = None

_THIS_DIR = Path(__file__).resolve().parent.parent.parent
_DEFAULT_PYTHON = str(_THIS_DIR / "ordering-mcp" / "venv" / "bin" / "python")
_DEFAULT_SERVER = str(_THIS_DIR / "ordering-mcp" / "server.py")

MCP_PYTHON = os.getenv("ORDERING_MCP_PYTHON", _DEFAULT_PYTHON)
MCP_SERVER = os.getenv("ORDERING_MCP_SERVER", _DEFAULT_SERVER)


def _make_client() -> MultiServerMCPClient:
    return MultiServerMCPClient({
        "ordering_server": {
            "transport": "stdio",
            "command": MCP_PYTHON,
            "args": [MCP_SERVER],
        }
    })


async def get_ordering_tools() -> list:
    global _ordering_tools
    if _ordering_tools is None:
        _ordering_tools = await _make_client().get_tools()
    return _ordering_tools
