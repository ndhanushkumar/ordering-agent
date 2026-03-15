"""
Ordering Agent — Multi-Agent System Entry Point.
Interactive CLI with multi-turn conversation memory and human-in-the-loop support.
"""

from dotenv import load_dotenv
load_dotenv()

import asyncio
import uuid
import json
from langchain_core.messages import HumanMessage
from langgraph.types import Command
from agents.orchestrator import create_orchestrator
from utils.helpers import extract_response_text


def handle_interrupt(interrupts) -> Command:
    """
    Pause execution and ask the human to approve, edit, or reject a tool call.
    Handles both Interrupt objects (LangGraph v1.1+ version="v2")
    and raw dict/list interrupt data (legacy format).
    """
    print("\n" + "=" * 50)
    print("⚠️  HUMAN APPROVAL REQUIRED")
    print("=" * 50)

    for item in interrupts:
        # Interrupt object (LangGraph v1.1+ version="v2") has .value attribute
        if hasattr(item, "value"):
            payload = item.value
        else:
            payload = item  # legacy dict format

        # payload can be a list of tool call dicts or a single dict
        tool_calls = payload if isinstance(payload, list) else [payload]

        for tc in tool_calls:
            if isinstance(tc, dict):
                print(f"\n🔧 Tool     : {tc.get('action') or tc.get('name') or 'unknown'}")
                args = tc.get("args") or tc.get("input") or {}
                print(f"📦 Arguments: {json.dumps(args, indent=2)}")
            else:
                print(f"\n📋 Details  : {tc}")

    print("\nOptions:")
    print("  [A] Approve — proceed as-is")
    print("  [E] Edit    — modify arguments")
    print("  [R] Reject  — cancel this action")

    while True:
        choice = input("\nYour decision (A/E/R): ").strip().upper()

        if choice == "A":
            return Command(resume={"decisions": [{"type": "approve"}]})

        elif choice == "E":
            print("Enter new arguments as JSON (e.g. {\"payment_amount\": 50.0}):")
            try:
                new_args = json.loads(input("New args: ").strip())
                return Command(resume={"decisions": [{"type": "edit", "args": new_args}]})
            except json.JSONDecodeError:
                print("❌ Invalid JSON — please try again.")

        elif choice == "R":
            feedback = input("Reason for rejection (optional): ").strip()
            return Command(resume={"decisions": [{"type": "reject", "feedback": feedback or "Rejected by user"}]})

        else:
            print("❌ Invalid choice — enter A, E, or R.")


def _get_interrupts(result) -> list:
    """
    Extract interrupts from either:
    - GraphOutput object (version="v2"): result.interrupts
    - Legacy dict result: result["__interrupt__"]
    """
    # LangGraph v1.1+ version="v2" — GraphOutput object
    if hasattr(result, "interrupts") and result.interrupts:
        return list(result.interrupts)
    # Legacy dict format
    if isinstance(result, dict) and "__interrupt__" in result:
        return result["__interrupt__"]
    return []


def _get_messages(result) -> list:
    """Extract messages from either GraphOutput or legacy dict result."""
    if hasattr(result, "value"):
        return result.value.get("messages", [])
    if isinstance(result, dict):
        return result.get("messages", [])
    return []


async def main():
    print("🤖 Ordering Agent — Orchestrated System")
    print("=" * 45)
    print("Ask about products, stock, cart, or orders.")
    print("Sensitive actions will require your approval.")
    print("Type 'quit' or 'exit' to stop.\n")

    orchestrator = create_orchestrator()
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    while True:
        user_input = input("You: ").strip()

        if not user_input:
            continue
        if user_input.lower() in ("quit", "exit"):
            print("👋 Goodbye!")
            break

        result = await orchestrator.ainvoke(
            {"messages": [HumanMessage(content=user_input)]},
            config=config,
        )

        # Handle interrupt loop — agent may pause multiple times
        while True:
            interrupts = _get_interrupts(result)
            if not interrupts:
                break
            command = handle_interrupt(interrupts)
            result = await orchestrator.ainvoke(command, config=config)

        messages = _get_messages(result)
        response_text = extract_response_text(messages)
        print(f"\n🤖 Agent: {response_text or 'No response received.'}\n")


if __name__ == "__main__":
    asyncio.run(main())
