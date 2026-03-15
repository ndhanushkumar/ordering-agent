from langchain_mcp_adapters.client import MultiServerMCPClient


_cart_tools = None

client = MultiServerMCPClient({
    "shopping_cart_server": {
        "transport": "stdio",
        "command": "/Users/dhanush/Downloads/Dev_Projects/shopping-cart-mcp/venv/bin/python",
        "args": ["/Users/dhanush/Downloads/Dev_Projects/shopping-cart-mcp/server.py"],
    }
})


async def get_cart_tools():
    global _cart_tools
    if _cart_tools is None:
        _cart_tools = await client.get_tools()
    return _cart_tools