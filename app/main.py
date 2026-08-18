import uuid
from typing import Optional, Literal
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from langgraph.types import Command

from app.graph.build_graph import build_graph

app = FastAPI(title="Agentic SDLC Pipeline")

# Built once at startup, reused across all requests — matches how every
# test script tonight built the graph a single time before use.
graph = build_graph()


class StartRequest(BaseModel):
    raw_requirements: str


class ReviewRequest(BaseModel):
    status: Literal["approved", "edited", "rejected"]
    feedback: Optional[str] = None


def _get_pause_info(thread_id: str) -> dict:
    """
    Reads the current graph state for a thread and extracts what a human
    reviewer needs to see: which stage is paused, and the interrupt payload.
    """
    config = {"configurable": {"thread_id": thread_id}}
    snapshot = graph.get_state(config)

    next_nodes = snapshot.next
    if not next_nodes:
        return {"thread_id": thread_id, "status": "finished", "next_node": None, "payload": None}

    interrupt_payload = None
    if snapshot.tasks and snapshot.tasks[0].interrupts:
        interrupt_payload = snapshot.tasks[0].interrupts[0].value

    return {
        "thread_id": thread_id,
        "status": "awaiting_review",
        "next_node": next_nodes[0],
        "payload": interrupt_payload,
    }


@app.post("/pipeline/start")
def start_pipeline(request: StartRequest):
    thread_id = str(uuid.uuid4())
    config = {"configurable": {"thread_id": thread_id}}

    graph.invoke({"raw_requirements": request.raw_requirements}, config=config)

    return _get_pause_info(thread_id)


@app.get("/pipeline/{thread_id}/state")
def get_pipeline_state(thread_id: str):
    try:
        return _get_pause_info(thread_id)
    except Exception as e:
        raise HTTPException(status_code=404, detail=f"Thread not found or error: {e}")


@app.post("/pipeline/{thread_id}/review")
def submit_review(thread_id: str, request: ReviewRequest):
    config = {"configurable": {"thread_id": thread_id}}

    current = _get_pause_info(thread_id)
    if current["status"] == "finished":
        raise HTTPException(status_code=400, detail="Pipeline has already finished; nothing to review.")

    graph.invoke(
        Command(resume={"status": request.status, "feedback": request.feedback}),
        config=config,
    )

    return _get_pause_info(thread_id)