"""
API Entry Point for the Ordering Agent System.
Supports multi-turn memory, human-in-the-loop, and SSE streaming.

Streaming endpoint: POST /query/stream
Regular endpoint:   POST /query
Resume endpoint:    POST /resume
"""

from fastapi import FastAPI, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
import uvicorn
import uuid
import json
from typing import Optional, Literal, AsyncGenerator

from langchain_core.messages import HumanMessage, AIMessageChunk
from langgraph.types import Command
from agents.orchestrator import create_orchestrator
from utils.helpers import extract_response_text

app = FastAPI(
    title="Ordering Agent API",
    description="Multi-agent ordering system with SSE streaming and human-in-the-loop",
    version="1.0.0"
)

orchestrator = create_orchestrator()


# ── Helpers ────────────────────────────────────────────────

def _get_interrupts(result) -> list:
    if hasattr(result, "interrupts") and result.interrupts:
        return list(result.interrupts)
    if isinstance(result, dict) and "__interrupt__" in result:
        return result["__interrupt__"]
    return []


def _get_messages(result) -> list:
    if hasattr(result, "value"):
        return result.value.get("messages", [])
    if isinstance(result, dict):
        return result.get("messages", [])
    return []


def _serialize_interrupts(interrupts: list) -> list:
    result = []
    for item in interrupts:
        if hasattr(item, "value"):
            result.append(item.value)
        elif isinstance(item, dict):
            result.append(item)
        else:
            result.append(str(item))
    return result


def _sse(event: str, data: dict) -> str:
    """Format a Server-Sent Event string."""
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


# ── Request / Response models ──────────────────────────────

class QueryRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None


class QueryResponse(BaseModel):
    response: str
    conversation_id: str
    interrupted: bool = False
    interrupt_data: Optional[list] = None


class ResumeRequest(BaseModel):
    conversation_id: str
    decision: Literal["approve", "edit", "reject"]
    args: Optional[dict] = None
    feedback: Optional[str] = None


# ── SSE Stream Generator ───────────────────────────────────

async def _stream_agent(
    input_data,
    config: dict,
) -> AsyncGenerator[str, None]:
    """
    Stream agent execution as SSE events:

    event: status   → reasoning steps (which agent/tool is running)
    event: token    → LLM response tokens as they're generated
    event: done     → final complete response
    event: interrupt → human approval required
    event: error    → something went wrong
    """
    try:
        async for event in orchestrator.astream_events(
            input_data,
            config=config,
            version="v2",
        ):
            kind = event.get("event")
            name = event.get("name", "")
            data = event.get("data", {})

            # ── Reasoning / status updates ──────────────────
            # Show which agent or tool is being called
            if kind == "on_chain_start" and name in (
                "inventory_agent", "cart_agent", "ordering_agent",
                "inventory_agent_tool", "cart_agent_tool", "ordering_agent_tool",
            ):
                yield _sse("status", {
                    "type": "agent_start",
                    "agent": name,
                    "message": f"🔄 Calling {name.replace('_', ' ').title()}..."
                })

            elif kind == "on_tool_start":
                tool_name = name or data.get("input", {})
                yield _sse("status", {
                    "type": "tool_start",
                    "tool": tool_name,
                    "message": f"🔧 Using tool: {tool_name}"
                })

            elif kind == "on_tool_end":
                yield _sse("status", {
                    "type": "tool_end",
                    "tool": name,
                    "message": f"✅ Tool {name} completed"
                })

            # ── LLM token streaming ──────────────────────────
            elif kind == "on_chat_model_stream":
                chunk = data.get("chunk")
                if chunk and isinstance(chunk, AIMessageChunk):
                    token = ""
                    # Handle str content
                    if isinstance(chunk.content, str) and chunk.content:
                        token = chunk.content
                    # Handle list content (Gemini/Anthropic tool blocks)
                    elif isinstance(chunk.content, list):
                        for block in chunk.content:
                            if isinstance(block, dict) and block.get("type") == "text":
                                token += block.get("text", "")
                    if token:
                        yield _sse("token", {"token": token})

            # ── Interrupt (HITL) ─────────────────────────────
            elif kind == "on_chain_end":
                output = data.get("output", {})
                interrupts = []
                if hasattr(output, "interrupts"):
                    interrupts = list(output.interrupts)
                elif isinstance(output, dict) and "__interrupt__" in output:
                    interrupts = output["__interrupt__"]

                if interrupts:
                    yield _sse("interrupt", {
                        "message": "⚠️ Action requires your approval.",
                        "interrupt_data": _serialize_interrupts(interrupts),
                    })
                    return

        # ── Final complete response ──────────────────────────
        # After all events, invoke once more to get final state
        final = await orchestrator.ainvoke(input_data, config=config)
        interrupts = _get_interrupts(final)
        if interrupts:
            yield _sse("interrupt", {
                "message": "⚠️ Action requires your approval.",
                "interrupt_data": _serialize_interrupts(interrupts),
            })
        else:
            messages = _get_messages(final)
            response_text = extract_response_text(messages)
            yield _sse("done", {
                "response": response_text or "No response received.",
                "conversation_id": config["configurable"]["thread_id"],
            })

    except Exception as e:
        yield _sse("error", {"message": str(e)})


# ── Endpoints ──────────────────────────────────────────────

@app.get("/")
async def root():
    return {"message": "Ordering Agent API is running"}


@app.post("/query/stream")
async def query_stream(request: QueryRequest):
    """
    Stream agent response as Server-Sent Events (SSE).

    Events emitted:
    - status  → agent/tool activity (reasoning steps)
    - token   → LLM response tokens in real-time
    - done    → final complete response
    - interrupt → human approval required (call /resume)
    - error   → something went wrong

    Test in Postman:
    - Set method to POST, URL to /query/stream
    - In Tests tab, observe the streamed events
    - Or use curl: curl -X POST http://localhost:8000/query/stream \\
        -H "Content-Type: application/json" \\
        -d '{"message": "What products do you have?"}' \\
        --no-buffer
    """
    thread_id = request.conversation_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    return StreamingResponse(
        _stream_agent(
            {"messages": [HumanMessage(content=request.message)]},
            config,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
            "X-Conversation-Id": thread_id,
        }
    )


@app.post("/query", response_model=QueryResponse)
async def query_agent(request: QueryRequest):
    """
    Standard (non-streaming) query endpoint.
    Returns full response after agent completes.
    Use /query/stream for real-time updates.
    """
    thread_id = request.conversation_id or str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    try:
        result = await orchestrator.ainvoke(
            {"messages": [HumanMessage(content=request.message)]},
            config=config,
        )

        interrupts = _get_interrupts(result)
        if interrupts:
            return QueryResponse(
                response="⚠️ Action requires your approval. Check `interrupt_data` and call `/resume`.",
                conversation_id=thread_id,
                interrupted=True,
                interrupt_data=_serialize_interrupts(interrupts),
            )

        messages = _get_messages(result)
        response_text = extract_response_text(messages)
        return QueryResponse(
            response=response_text or "Unable to process request. Please try again.",
            conversation_id=thread_id,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/resume", response_model=QueryResponse)
async def resume_agent(request: ResumeRequest):
    """Resume a paused agent after human approval."""
    config = {"configurable": {"thread_id": request.conversation_id}}

    if request.decision == "approve":
        command = Command(resume={"decisions": [{"type": "approve"}]})
    elif request.decision == "edit":
        command = Command(resume={"decisions": [{"type": "edit", "args": request.args or {}}]})
    else:
        command = Command(resume={"decisions": [{"type": "reject", "feedback": request.feedback or "Rejected by user"}]})

    try:
        result = await orchestrator.ainvoke(command, config=config)

        interrupts = _get_interrupts(result)
        if interrupts:
            return QueryResponse(
                response="⚠️ Another action requires your approval.",
                conversation_id=request.conversation_id,
                interrupted=True,
                interrupt_data=_serialize_interrupts(interrupts),
            )

        messages = _get_messages(result)
        response_text = extract_response_text(messages)
        return QueryResponse(
            response=response_text or "Unable to process request. Please try again.",
            conversation_id=request.conversation_id,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/resume/stream")
async def resume_stream(request: ResumeRequest):
    """Resume a paused agent with streaming response."""
    config = {"configurable": {"thread_id": request.conversation_id}}

    if request.decision == "approve":
        command = Command(resume={"decisions": [{"type": "approve"}]})
    elif request.decision == "edit":
        command = Command(resume={"decisions": [{"type": "edit", "args": request.args or {}}]})
    else:
        command = Command(resume={"decisions": [{"type": "reject", "feedback": request.feedback or "Rejected by user"}]})

    return StreamingResponse(
        _stream_agent(command, config),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        }
    )


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)
