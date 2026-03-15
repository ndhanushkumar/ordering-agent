from pathlib import Path
from langchain.agents import create_agent
from langchain.tools import tool
from config.setting import get_llm
from tools.inventory_tools import get_inventory_tools


def _load_prompt() -> str:
    prompt_path = Path(__file__).parent.parent / "prompts" / "inventory_agent.md"
    return prompt_path.read_text()


async def create_inventory_agent():
    llm = get_llm()
    tools = await get_inventory_tools()
    system_prompt = _load_prompt()

    return create_agent(
        model=llm,
        tools=tools,
        system_prompt=system_prompt
    )
