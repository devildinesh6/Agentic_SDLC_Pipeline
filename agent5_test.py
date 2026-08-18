from app.agents.agent1_requirements import agent1_node
from app.agents.agent2_design import agent2_node
from app.agents.agent3_codegen import agent3_node
from app.agents.agent4_testgen import agent4_node
from app.agents.agent5_testreport import agent5_node

state = {
    "raw_requirements": "Build a simple to-do list app where users can add, "
                         "complete, and delete tasks. Users should be able to "
                         "see only their own tasks after logging in.",
}

state.update(agent1_node(state))
print("=== Agent 1 done ===")

state.update(agent2_node(state))
print("=== Agent 2 done ===")

state.update(agent3_node(state))
print("=== Agent 3 done ===")

state.update(agent4_node(state))
print("=== Agent 4 done ===")

state.update(agent5_node(state))
print("=== Agent 5 done ===\n")

report = state["test_report"]

print("OVERALL STATUS:", report.overall_status)
print("TOTAL TESTS:", report.total_tests)
print("PASSED:", report.passed_count)
print("FAILED:", report.failed_count)
print("\nSUMMARY:\n", report.summary)

if report.failures:
    print("\nFAILURES:")
    for f in report.failures:
        print(f"\n  Test: {f.test_name}")
        print(f"  Reason: {f.reason}")
        print(f"  Likely cause: {f.likely_cause}")

print("\nRECOMMENDATION:", report.recommendation)
print("Review status:", state["test_report_review_status"])