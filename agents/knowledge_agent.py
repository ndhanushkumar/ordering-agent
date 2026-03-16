from pathlib import Path

from langchain.agents import create_agent

from config.setting import get_llm
from tools.knowledge_tools import get_knowledge_tools


def _load_prompt() -> str:
    prompt_path = Path(__file__).parent.parent / "prompts" / "knowledge_agent.md"
    return prompt_path.read_text()


async def create_knowledge_agent():
    llm = get_llm()
    tools = get_knowledge_tools()
    system_prompt = _load_prompt()

    return create_agent(
        model=llm,
        tools=tools,
        system_prompt=system_prompt,
    )

