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


def handle_interrupt(interrupt_data) -> Command:
    """
    Pause execution and ask the human to approve, edit, or reject a tool call.
    Returns a Command to resume the graph.
    """
    print("\n" + "="*50)
    print("⚠️  HUMAN APPROVAL REQUIRED")
    print("="*50)

    for item in interrupt_data:
        print(f"\n🔧 Tool     : {item.get('action')}")
        print(f"📦 Arguments: {json.dumps(item.get('args', {}), indent=2)}")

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

        # First invocation with user message
        result = await orchestrator.ainvoke(
            {"messages": [HumanMessage(content=user_input)]},
            config=config,
        )

        # Handle interrupt loop — agent may pause multiple times
        while "__interrupt__" in result:
            interrupt_data = result["__interrupt__"]
            command = handle_interrupt(interrupt_data)

            # Resume with human decision
            result = await orchestrator.ainvoke(command, config=config)

        messages = result.get("messages", [])
        response_text = extract_response_text(messages)
        print(f"\n🤖 Agent: {response_text or 'No response received.'}\n")


if __name__ == "__main__":
    asyncio.run(main())
