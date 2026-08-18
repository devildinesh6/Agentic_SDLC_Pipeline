from app.agents.agent1_requirements import agent1_node
from app.agents.agent2_design import agent2_node

# Step 1: get real user stories from Agent 1
state = {
    "raw_requirements": "Build a simple to-do list app where users can add, "
                         "complete, and delete tasks. Users should be able to "
                         "see only their own tasks after logging in.",
}
state.update(agent1_node(state))

print("=== Agent 1 produced user stories, feeding into Agent 2 ===\n")

# Step 2: feed that into Agent 2
state.update(agent2_node(state))

design = state["design_doc"]
print("FUNCTIONAL OVERVIEW:\n", design.functional_overview)
print("\nARCHITECTURE SUMMARY:\n", design.architecher_summary)

print("\nDATA MODEL:")
for entity in design.data_model:
    print(f"  - {entity.name}: {entity.fields}")
    if entity.relationship:
        print(f"    relationship: {entity.relationship}")

print("\nAPI ENDPOINTS:")
for ep in design.api_endpoints:
    print(f"  {ep.method} {ep.path} -> {ep.descreption} (stories: {ep.linked_story_ids})")

print("\nOPEN QUESTIONS:", design.open_questions)
print("\nReview status:", state["design_doc_review_status"])