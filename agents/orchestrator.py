"""
Orchestrator Agent — routes user requests to the appropriate specialist agent using tools.
"""

from pathlib import Path
from langchain.agents import create_agent
from langchain_core.tools import tool
from langgraph.checkpoint.memory import InMemorySaver
from config.setting import get_llm
from agents.inventory_agent import create_inventory_agent
from agents.cart_agent import create_cart_agent
from agents.ordering_agent import create_ordering_agent
from agents.knowledge_agent import create_knowledge_agent
from utils.helpers import extract_response_text, friendly_error, is_tool_error

# Lazy caches — sub-agents created once on first call
_inventory_agent = None
_cart_agent = None
_ordering_agent = None
_knowledge_agent = None


async def _get_inventory_agent():
    global _inventory_agent
    if _inventory_agent is None:
        _inventory_agent = await create_inventory_agent()
    return _inventory_agent


async def _get_cart_agent():
    global _cart_agent
    if _cart_agent is None:
        _cart_agent = await create_cart_agent()
    return _cart_agent


async def _get_ordering_agent():
    global _ordering_agent
    if _ordering_agent is None:
        _ordering_agent = await create_ordering_agent()
    return _ordering_agent


async def _get_knowledge_agent():
    global _knowledge_agent
    if _knowledge_agent is None:
        _knowledge_agent = await create_knowledge_agent()
    return _knowledge_agent


@tool("inventory_agent")
async def inventory_agent_tool(query: str) -> str:
    """Use for ANY questions about products, stock levels, inventory, or the catalog."""
    agent = await _get_inventory_agent()
    response = await agent.ainvoke({"messages": [("user", query)]})
    messages = response.get("messages", [])
    result = extract_response_text(messages)
    if is_tool_error(result):
        return friendly_error(result, "inventory_agent")
    return result or "Unable to retrieve inventory info. Please try again."


@tool("cart_agent")
async def cart_agent_tool(query: str) -> str:
    """Use for ANY shopping cart operations — create, view, update, or delete a cart."""
    agent = await _get_cart_agent()
    response = await agent.ainvoke({"messages": [("user", query)]})
    messages = response.get("messages", [])
    result = extract_response_text(messages)
    if is_tool_error(result):
        return friendly_error(result, "cart_agent")
    return result or "Unable to process cart request. Please try again."


@tool("ordering_agent")
async def ordering_agent_tool(query: str) -> str:
    """Use for placing orders, viewing orders, submitting payments, or cancelling orders."""
    agent = await _get_ordering_agent()
    response = await agent.ainvoke({"messages": [("user", query)]})
    messages = response.get("messages", [])
    result = extract_response_text(messages)
    if is_tool_error(result):
        return friendly_error(result, "ordering_agent")
    return result or "Unable to process order request. Please try again."


@tool("knowledge_agent")
async def knowledge_agent_tool(query: str) -> str:
    """Use for policy and FAQ questions about shipping, returns, refunds, or payment policies."""
    agent = await _get_knowledge_agent()
    response = await agent.ainvoke({"messages": [("user", query)]})
    messages = response.get("messages", [])
    result = extract_response_text(messages)
    if is_tool_error(result):
        return friendly_error(result, "knowledge_agent")
    return result or "Unable to retrieve policy information. Please try again."


def _load_prompt() -> str:
    prompt_path = Path(__file__).parent.parent / "prompts" / "orchestrator.md"
    return prompt_path.read_text()


def create_orchestrator():
    llm = get_llm()
    system_prompt = _load_prompt()
    checkpointer = InMemorySaver()

    agent = create_agent(
        model=llm,
        tools=[
            inventory_agent_tool,
            cart_agent_tool,
            ordering_agent_tool,
            knowledge_agent_tool,
        ],
        system_prompt=system_prompt,
        checkpointer=checkpointer,
    )
    return agent
