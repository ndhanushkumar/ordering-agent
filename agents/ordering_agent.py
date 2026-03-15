"""
Ordering Agent — handles cart-to-order conversion, order retrieval, and cancellations.
Human-in-the-loop enabled for cart_to_order and submit_payment.
"""

from pathlib import Path
from langchain.agents import create_agent
from langchain.agents.middleware import HumanInTheLoopMiddleware
from langgraph.checkpoint.memory import InMemorySaver
from config.setting import get_llm
from tools.ordering_tools import get_ordering_tools


async def create_ordering_agent():
    llm = get_llm()
    tools = await get_ordering_tools()
    system_prompt = (Path(__file__).parent.parent / "prompts" / "ordering_agent.md").read_text()

    return create_agent(
        model=llm,
        tools=tools,
        system_prompt=system_prompt,
        checkpointer=InMemorySaver(),
        middleware=[
            HumanInTheLoopMiddleware(
                interrupt_on={
                    "cart_to_order": True,       # pause before placing order
                    "submit_payment": True,       # pause before charging
                    "cancel_order": True,         # pause before cancelling
                    "get_my_orders": False,       # safe — no approval needed
                }
            )
        ],
    )
