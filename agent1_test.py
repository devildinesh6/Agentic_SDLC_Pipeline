from app.agents.agent1_requirements import agent1_node

test_state = {
    "raw_requirements": "Build a simple to-do list app where users can add, "
                         "complete, and delete tasks. Users should be able to "
                         "see only their own tasks after logging in.",
}

result = agent1_node(test_state) # type: ignore

for story in result["user_stories"].stories:
    print(f"\n[{story.id}] {story.title} (priority: {story.priority})")
    print(f"  As a {story.as_a}, I want {story.i_want}, so that {story.so_that}")
    print("  Acceptance criteria:")
    for ac in story.acceptance_criteria:
        print(f"    - {ac}")

print("\nAssumptions:", result["user_stories"].accemptions)
print("\nReview status:", result["user_stories_review_status"])