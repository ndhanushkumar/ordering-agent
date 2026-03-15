import os
from langchain_mcp_adapters.client import MultiServerMCPClient
from dotenv import load_dotenv

load_dotenv()

_ordering_tools = None

MCP_PYTHON = os.getenv("ORDERING_MCP_PYTHON", "../ordering-mcp/venv/bin/python")
MCP_SERVER = os.getenv("ORDERING_MCP_SERVER", "../ordering-mcp/server.py")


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
