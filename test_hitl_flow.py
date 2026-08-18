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
                            "add, complete, and delete tasks. Users should "
                            "see only their own tasks after logging in.",
    },
    config=config,
)
print("=== Paused after Agent 1 ===")
print("Next node:", graph.get_state(config).next)

# --- Step 2: Approve user stories -> Agent 2 runs, pauses at review_design ---
graph.invoke(
    Command(resume={"status": "approved", "feedback": None}),
    config=config,
)
print("\n=== Paused after Agent 2 ===")
print("Next node:", graph.get_state(config).next)

# --- Step 3: Approve design doc -> Agent 3 runs (incl. sandbox), pauses at review_code ---
result = graph.invoke(
    Command(resume={"status": "approved", "feedback": None}),
    config=config,
)
print("\n=== Paused after Agent 3 ===")
print("Next node:", graph.get_state(config).next)

sandbox = result.get("sandbox_result")
print("\nSandbox success:", sandbox["success"] if sandbox else None)
print("Sandbox stderr:", sandbox["stderr"] if sandbox else None)

# --- Step 4: Approve generated code -> pipeline finishes ---
final_result = graph.invoke(
    Command(resume={"status": "approved", "feedback": None}),
    config=config,
)
print("\n=== Pipeline finished ===")
print("Next node:", graph.get_state(config).next)
print("\nFinal statuses:")
print(" user_stories:", final_result["user_stories_review_status"])
print(" design_doc:", final_result["design_doc_review_status"])
print(" generated_code:", final_result["generated_code_review_status"])