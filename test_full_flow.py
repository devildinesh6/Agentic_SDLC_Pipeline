import uuid
from langgraph.types import Command
from app.graph.build_graph import build_graph

graph = build_graph()

thread_id = str(uuid.uuid4())
config = {"configurable": {"thread_id": thread_id}}

print(f"Starting run with thread_id: {thread_id}\n")

# --- Step 1: Run the graph. Pauses after Agent 1, waiting on user_stories review. ---
result = graph.invoke(
    {
        "raw_requirements": "Build a simple to-do list app where users can "
                            "add, complete, and delete tasks. Users should "
                            "see only their own tasks after logging in.",
    }, # pyright: ignore[reportArgumentType]
    config=config, # pyright: ignore[reportArgumentType]
)

print("=== Paused after Agent 1 (awaiting user stories review) ===")
print("Next node:", graph.get_state(config).next) # pyright: ignore[reportArgumentType]
print()

# --- Step 2: Human approves the user stories. Graph should move to Agent 2. ---
result = graph.invoke(
    Command(resume={"status": "approved", "feedback": None}),
    config=config, # pyright: ignore[reportArgumentType]
)

print("=== Resumed. Agent 2 ran, now paused (awaiting design doc review) ===")
print("Next node:", graph.get_state(config).next) # type: ignore
design = result.get("design_doc")
if design:
    print("\nFunctional overview:\n", design.functional_overview)
print()

# --- Step 3: Human approves the design doc. Graph should finish. ---
final_result = graph.invoke(
    Command(resume={"status": "approved", "feedback": None}),
    config=config, # pyright: ignore[reportArgumentType]
)

print("=== Resumed. Pipeline finished. ===")
print("Next node:", graph.get_state(config).next)  # pyright: ignore[reportArgumentType] # should be empty tuple = done
print("\nFinal user_stories_review_status:", final_result["user_stories_review_status"])
print("Final design_doc_review_status:", final_result["design_doc_review_status"])