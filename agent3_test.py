from app.agents.agent1_requirements import agent1_node
from app.agents.agent2_design import agent2_node
from app.agents.agent3_codegen import agent3_node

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
print("=== Agent 3 done ===\n")

code = state["generated_code"]
print("ENTRY POINT:", code.entry_point)
print("DEPENDENCIES:", code.dependencies)
print("SETUP NOTES:", code.setup_notes)

print("\nFILES:")
for f in code.files:
    print(f"\n--- {f.filename} ({f.purpose}) ---")
    print(f.content)

print("\nReview status:", state["generated_code_review_status"])