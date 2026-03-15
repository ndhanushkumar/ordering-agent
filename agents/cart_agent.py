


from pathlib import Path
from langchain.agents import create_agent
from config.setting import get_llm
from tools.cart_tools import get_cart_tools


async def create_cart_agent():
    llm = get_llm()
    tools = await get_cart_tools()
    system_prompt = Path(__file__).parent.parent / "prompts" / "cart_agent.md"
    return create_agent(
        model=llm,
        tools=tools,
        system_prompt=system_prompt.read_text(),
    )