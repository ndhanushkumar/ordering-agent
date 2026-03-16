from langchain.tools import tool

from knowledge.rag_store import search as search_knowledge_store


@tool("search_knowledge")
def search_knowledge(query: str) -> str:
    """Use for policy/FAQ questions about shipping, returns, refunds, and payments."""
    matches = search_knowledge_store(query, k=4)
    if not matches:
        return "No matching policy information was found in the knowledge documents."

    lines = ["Knowledge matches:"]
    for item in matches:
        lines.append(
            f"- [{item['rank']}] {item['source']} ({item['section']}) | "
            f"score={item['score']:.4f} | {item['snippet']}"
        )
    return "\n".join(lines)


def get_knowledge_tools() -> list:
    return [search_knowledge]

