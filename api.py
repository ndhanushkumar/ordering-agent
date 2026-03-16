"""
API Entry Point for the Ordering Agent System.
Supports multi-turn memory, human-in-the-loop, and SSE streaming.

Endpoints:
  POST /query/stream  → streaming SSE (recommended)
  POST /query         → standard blocking response
  POST /resume/stream → resume after HITL with streaming
  POST /resume        → resume after HITL blocking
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
    out = []
    for item in interrupts:
        if hasattr(item, "value"):
            out.append(item.value)
        elif isinstance(item, dict):
            out.append(item)
        else:
            out.append(str(item))
    return out


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _extract_token(chunk) -> str:
    """Extract text token from AIMessageChunk — handles str and list content."""
    token = ""
    if isinstance(chunk.content, str):
        token = chunk.content
    elif isinstance(chunk.content, list):
        for block in chunk.content:
            if isinstance(block, dict) and block.get("type") == "text":
                token += block.get("text", "")
    return token


# ── SSE Stream Generator ───────────────────────────────────

async def _stream_agent(input_data, config: dict) -> AsyncGenerator[str, None]:
    """
    Stream using astream() with stream_mode=["messages", "updates"].

    - "messages" mode  → surfaces LLM tokens in real time
    - "updates" mode   → surfaces node updates AND __interrupt__ signals

    SSE Events:
      status    → agent/tool activity
      token     → LLM token chunk
      interrupt → HITL approval needed — call /resume
      done      → final response
      error     → something went wrong
    """
    thread_id = config["configurable"]["thread_id"]

    try:
        async for chunk in orchestrator.astream(
            input_data,
            config=config,
            stream_mode=["messages", "updates"],
            subgraphs=True,
        ):
            # chunk is a StreamPart with "type", "data", "ns"
            chunk_type = chunk.get("type") if isinstance(chunk, dict) else getattr(chunk, "type", None)
            chunk_data = chunk.get("data") if isinstance(chunk, dict) else getattr(chunk, "data", None)
            chunk_ns   = chunk.get("ns",   []) if isinstance(chunk, dict) else getattr(chunk, "ns",   [])

            if chunk_data is None:
                # Older LangGraph — chunk is a tuple (stream_mode, data)
                if isinstance(chunk, tuple) and len(chunk) == 2:
                    chunk_type, chunk_data = chunk
                else:
                    continue

            # ── Token streaming (messages mode) ──────────
            if chunk_type == "messages":
                msg = chunk_data[0] if isinstance(chunk_data, tuple) else chunk_data
                if isinstance(msg, AIMessageChunk):
                    token = _extract_token(msg)
                    if token:
                        yield _sse("token", {"token": token})

            # ── Node updates + interrupt detection ────────
            elif chunk_type == "updates":
                data = chunk_data if isinstance(chunk_data, dict) else {}

                # ── Interrupt detected ─────────────────
                if "__interrupt__" in data:
                    raw_interrupts = data["__interrupt__"]
                    serialized = _serialize_interrupts(
                        raw_interrupts if isinstance(raw_interrupts, list) else [raw_interrupts]
                    )
                    yield _sse("interrupt", {
                        "message": "⚠️ Action requires your approval. Call POST /resume with your decision.",
                        "conversation_id": thread_id,
                        "interrupt_data": serialized,
                    })
                    return  # stop streaming — wait for resume

                # ── Status: which node/agent ran ───────
                for node_name in data.keys():
                    if node_name.startswith("__"):
                        continue
                    label = node_name.replace("_tool", "").replace("_", " ").title()
                    yield _sse("status", {
                        "type": "node_update",
                        "node": node_name,
                        "message": f"✅ {label} completed"
                    })

        # ── Stream ended normally — emit done ─────────────
        # Get final state from checkpointer
        final = await orchestrator.ainvoke(
            None,  # no new input — just get current state
            config=config,
        ) if False else await orchestrator.aget_state(config)

        # aget_state returns StateSnapshot
        if hasattr(final, "values"):
            messages = final.values.get("messages", [])
            next_step = final.next

            # If graph is still waiting (interrupt state)
            if next_step and "__interrupt__" in str(final.tasks):
                interrupts = []
                for task in final.tasks:
                    if hasattr(task, "interrupts"):
                        interrupts.extend(task.interrupts)
                if interrupts:
                    yield _sse("interrupt", {
                        "message": "⚠️ Action requires your approval. Call POST /resume with your decision.",
                        "conversation_id": thread_id,
                        "interrupt_data": _serialize_interrupts(interrupts),
                    })
                    return

            response_text = extract_response_text(messages)
            yield _sse("done", {
                "response": response_text or "No response received.",
                "conversation_id": thread_id,
            })

    except Exception as e:
        yield _sse("error", {"message": str(e)})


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


# ── Endpoints ──────────────────────────────────────────────

@app.get("/")
async def root():
    return {"message": "Ordering Agent API is running"}


@app.post("/query/stream")
async def query_stream(request: QueryRequest):
    """
    Stream agent response as Server-Sent Events.

    SSE Events:
      status    → agent/tool activity (reasoning steps)
      token     → LLM tokens in real-time
      done      → final complete response
      interrupt → HITL approval needed (call /resume)
      error     → something went wrong

    curl test:
      curl -X POST http://localhost:8000/query/stream
        -H "Content-Type: application/json"
        -d '{"message": "What products do you have?"}'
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
    """Standard blocking query — returns full response after completion."""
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
        return QueryResponse(
            response=extract_response_text(messages) or "Unable to process request.",
            conversation_id=thread_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/resume/stream")
async def resume_stream(request: ResumeRequest):
    """Resume a paused agent with streaming SSE response."""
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


@app.post("/resume", response_model=QueryResponse)
async def resume_agent(request: ResumeRequest):
    """Resume a paused agent — blocking response."""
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
        return QueryResponse(
            response=extract_response_text(messages) or "Unable to process request.",
            conversation_id=request.conversation_id,
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=False)
