from langchain_mcp_adapters.client import MultiServerMCPClient

_ordering_tools = None

client = MultiServerMCPClient({
    "ordering_server": {
        "transport": "stdio",
        "command": "/Users/dhanush/Downloads/Dev_Projects/ordering-mcp/venv/bin/python",
        "args": ["/Users/dhanush/Downloads/Dev_Projects/ordering-mcp/server.py"],
    }
})


async def get_ordering_tools() -> list:
    """Lazily load and cache ordering tools from the Ordering MCP server."""
    global _ordering_tools
    if _ordering_tools is None:
        _ordering_tools = await client.get_tools()
    return _ordering_tools
