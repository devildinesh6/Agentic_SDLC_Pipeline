import uuid
from langgraph.types import Command
from app.graph.build_graph import build_graph

graph = build_graph()

thread_id = str(uuid.uuid4())
config = {"configurable": {"thread_id": thread_id}}

print(f"Starting run with thread_id: {thread_id}\n")

def approve():
    return graph.invoke(
        Command(resume={"status": "approved", "feedback": None}),
        config=config,
    )

#  Stage 1: Requirements -> Agent 1 -> pause at review_stories 
graph.invoke(
    {
        "raw_requirements": "Build a simple to-do list app where users can "
                            "add, complete, and delete tasks. Users should "
                            "see only their own tasks after logging in.",
    }, # type: ignore
    config=config,
)
print("=== Paused after Agent 1 ===  next:", graph.get_state(config).next)

#  Stage 2: Approve stories -> Agent 2 -> pause at review_design
approve()
print("=== Paused after Agent 2 ===  next:", graph.get_state(config).next)

#  Stage 3: Approve design -> Agent 3 -> pause at review_code
result = approve()
print("=== Paused after Agent 3 ===  next:", graph.get_state(config).next)
sandbox = result.get("sandbox_result")
print("   sandbox success:", sandbox["success"] if sandbox else None)

# Stage 4: Approve code -> Agent 4 -> pause at review_tests
result = approve()
print("=== Paused after Agent 4 ===  next:", graph.get_state(config).next)
test_run = result.get("test_run_result")
print("   test run success:", test_run["success"] if test_run else None)

# Stage 5: Approve tests -> Agent 5 -> pause at review_report
result = approve()
print("=== Paused after Agent 5 ===  next:", graph.get_state(config).next)
report = result.get("test_report")
if report:
    print(f"   overall_status: {report.overall_status}")
    print(f"   recommendation: {report.recommendation}")

# Stage 6: Approve report -> pipeline finishes
final_result = approve()
print("\n=== Pipeline finished ===  next:", graph.get_state(config).next)

print("\nFinal statuses:")
print(" user_stories:", final_result["user_stories_review_status"])
print(" design_doc:", final_result["design_doc_review_status"])
print(" generated_code:", final_result["generated_code_review_status"])
print(" test_cases:", final_result["test_cases_review_status"])
print(" test_report:", final_result["test_report_review_status"])