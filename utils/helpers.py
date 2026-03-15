"""
Utility helpers shared across agents.
"""


def extract_response_text(messages: list) -> str:
    """
    Walk messages in reverse and return the first non-empty text content.
    Handles both str and list content (tool-use blocks from Gemini/Anthropic).
    """
    for msg in reversed(messages):
        content = getattr(msg, "content", "")

        # content is a plain string
        if isinstance(content, str) and content.strip():
            return content.strip()

        # content is a list of blocks e.g. [{"type": "text", "text": "..."}]
        if isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    text = block.get("text", "").strip()
                    if text:
                        return text

    return ""
