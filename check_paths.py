"""
Run this to verify all MCP paths resolve correctly before starting the agent.
Usage: python check_paths.py
"""

from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv()

BASE = Path(__file__).resolve().parent.parent

print(f"\n📁 Base directory: {BASE}\n")

mcps = {
    "SAP Inventory MCP": {
        "python": os.getenv("SAP_INVENTORY_MCP_PYTHON",  str(BASE / "sap-inventory-mcp/venv/bin/python")),
        "server": os.getenv("SAP_INVENTORY_MCP_SERVER",  str(BASE / "sap-inventory-mcp/server.py")),
    },
    "Shopping Cart MCP": {
        "python": os.getenv("SHOPPING_CART_MCP_PYTHON", str(BASE / "shopping-cart-mcp/venv/bin/python")),
        "server": os.getenv("SHOPPING_CART_MCP_SERVER", str(BASE / "shopping-cart-mcp/server.py")),
    },
    "Ordering MCP": {
        "python": os.getenv("ORDERING_MCP_PYTHON",      str(BASE / "ordering-mcp/venv/bin/python")),
        "server": os.getenv("ORDERING_MCP_SERVER",      str(BASE / "ordering-mcp/server.py")),
    },
}

all_ok = True
for name, paths in mcps.items():
    print(f"🔧 {name}")
    for key, path in paths.items():
        exists = Path(path).exists()
        status = "✅" if exists else "❌"
        print(f"  {status} {key}: {path}")
        if not exists:
            all_ok = False
    print()

if all_ok:
    print("✅ All paths OK — you can run the agent!\n")
else:
    print("❌ Some paths are missing. Either:")
    print("   1. Clone missing MCP repos as siblings of ordering-agent")
    print("   2. Set correct paths in .env using SAP_INVENTORY_MCP_PYTHON etc.\n")
