"""
API Entry Point for the Ordering Agent System.
Supports multi-turn memory and human-in-the-loop via interrupt/resume endpoints.
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import uvicorn
import uuid
from typing import Optional, Literal

from langchain_core.messages import HumanMessage
from langgraph.types import Command
from agents.orchestrator import create_orchestrator
from utils.helpers import extract_response_text

app = FastAPI(
    title="Ordering Agent API",
    description="Multi-agent ordering system with human-in-the-loop support",
    version="1.0.0"
)

orchestrator = create_orchestrator()


def _get_interrupts(result) -> list:
    """Extract interrupts from GraphOutput (v2) or legacy dict."""
    if hasattr(result, "interrupts") and result.interrupts:
        return list(result.interrupts)
    if isinstance(result, dict) and "__interrupt__" in result:
        return result["__interrupt__"]
    return []


def _get_messages(result) -> list:
    """Extract messages from GraphOutput (v2) or legacy dict."""
    if hasattr(result, "value"):
        return result.value.get("messages", [])
    if isinstance(result, dict):
        return result.get("messages", [])
    return []


def _serialize_interrupts(interrupts: list) -> list:
    """Convert Interrupt objects to JSON-serializable dicts."""
    result = []
    for item in interrupts:
        if hasattr(item, "value"):
            result.append(item.value)
        elif isinstance(item, dict):
            result.append(item)
        else:
            result.append(str(item))
    return result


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


@app.post("/query", response_model=QueryResponse)
async def query_agent(request: QueryRequest):
    """Send a query to the ordering agent."""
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
    """Resume a paused agent after human review."""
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
                response="⚠️ Another action requires your approval. Check `interrupt_data` and call `/resume` again.",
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


@app.get("/health")
async def health_check():
    return {"status": "healthy"}


if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)
