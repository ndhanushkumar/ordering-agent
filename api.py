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


# ── Request / Response models ──────────────────────────────────────────────

class QueryRequest(BaseModel):
    message: str
    conversation_id: Optional[str] = None


class QueryResponse(BaseModel):
    response: str
    conversation_id: str
    interrupted: bool = False          # True if waiting for human approval
    interrupt_data: Optional[list] = None  # Tool + args that need approval


class ResumeRequest(BaseModel):
    conversation_id: str
    decision: Literal["approve", "edit", "reject"]
    args: Optional[dict] = None        # for "edit" — new tool arguments
    feedback: Optional[str] = None     # for "reject" — reason


# ── Endpoints ──────────────────────────────────────────────────────────────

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

        # Check if agent paused for human approval
        if "__interrupt__" in result:
            return QueryResponse(
                response="⚠️ Action requires your approval. Check `interrupt_data` and call `/resume`.",
                conversation_id=thread_id,
                interrupted=True,
                interrupt_data=result["__interrupt__"],
            )

        messages = result.get("messages", [])
        response_text = extract_response_text(messages)
        return QueryResponse(
            response=response_text or "Unable to process request. Please try again.",
            conversation_id=thread_id,
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/resume", response_model=QueryResponse)
async def resume_agent(request: ResumeRequest):
    """
    Resume a paused agent after human review.

    - decision=approve  → proceed with original tool call
    - decision=edit     → proceed with modified args (pass `args`)
    - decision=reject   → cancel the tool call (pass optional `feedback`)
    """
    config = {"configurable": {"thread_id": request.conversation_id}}

    if request.decision == "approve":
        command = Command(resume={"decisions": [{"type": "approve"}]})
    elif request.decision == "edit":
        command = Command(resume={"decisions": [{"type": "edit", "args": request.args or {}}]})
    else:
        command = Command(resume={"decisions": [{"type": "reject", "feedback": request.feedback or "Rejected by user"}]})

    try:
        result = await orchestrator.ainvoke(command, config=config)

        # Agent may interrupt again (e.g. approve order → now approve payment)
        if "__interrupt__" in result:
            return QueryResponse(
                response="⚠️ Another action requires your approval. Check `interrupt_data` and call `/resume` again.",
                conversation_id=request.conversation_id,
                interrupted=True,
                interrupt_data=result["__interrupt__"],
            )

        messages = result.get("messages", [])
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
