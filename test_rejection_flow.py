import uuid
from langgraph.types import Command
from app.graph.build_graph import build_graph

graph = build_graph()

thread_id = str(uuid.uuid4())
config = {"configurable": {"thread_id": thread_id}}

print(f"Starting run with thread_id: {thread_id}\n")

# --- Step 1: Run Agent 1, pause at review_stories ---
graph.invoke(
    {
        "raw_requirements": "Build a simple to-do list app where users can "
                            "add, complete, and delete tasks.",
    }, # type: ignore
    config=config, # pyright: ignore[reportArgumentType]
)
print("First Agent 1 run done. Paused at:", graph.get_state(config).next) # pyright: ignore[reportArgumentType]

# --- Step 2: REJECT the user stories. Should loop back to agent1. ---
graph.invoke(
    Command(resume={"status": "rejected", "feedback": "Too vague, add more detail"}),
    config=config, # pyright: ignore[reportArgumentType]
)
print("Rejected. Agent 1 re-ran. Paused at:", graph.get_state(config).next) # pyright: ignore[reportArgumentType]

# --- Step 3: Now APPROVE. Should proceed to agent2 this time. ---
result = graph.invoke(
    Command(resume={"status": "approved", "feedback": None}),
    config=config, # pyright: ignore[reportArgumentType]
)
print("Approved this time. Paused at:", graph.get_state(config).next) # pyright: ignore[reportArgumentType]
print("\nhuman_feedback still in state:", result.get("human_feedback"))