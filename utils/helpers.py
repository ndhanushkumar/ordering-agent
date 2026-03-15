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

        if isinstance(content, str) and content.strip():
            return content.strip()

        if isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    text = block.get("text", "").strip()
                    if text:
                        return text

    return ""


def is_tool_error(result: str) -> bool:
    """Check if a tool response is an error JSON."""
    import json
    try:
        data = json.loads(result)
        return isinstance(data, dict) and data.get("error") is True
    except Exception:
        return False


def friendly_error(result: str, tool_name: str) -> str:
    """Convert a raw error JSON into a friendly message for the agent."""
    import json
    try:
        data = json.loads(result)
        if data.get("error"):
            msg = data.get("message", "Unknown error")
            code = data.get("status_code", "")
            suffix = f" (HTTP {code})" if code else ""
            return f"⚠️ {tool_name} failed: {msg}{suffix}"
    except Exception:
        pass
    return result
