from app.agents.agent1_requirements import agent1_node
from app.agents.agent2_design import agent2_node
from app.agents.agent3_codegen import agent3_node
from app.agents.agent4_testgen import agent4_node
from debug_writes import write_files_to_disk

state = {
    "raw_requirements": "Build a simple to-do list app where users can add, "
                         "complete, and delete tasks. Users should be able to "
                         "see only their own tasks after logging in.",
}
state.update(agent1_node(state)) # type: ignore
print("=== Agent 1 done ===")

state.update(agent2_node(state)) # type: ignore
print("=== Agent 2 done ===")

state.update(agent3_node(state)) # type: ignore
print("=== Agent 3 done ===")

state.update(agent4_node(state)) # type: ignore
write_files_to_disk(state["generated_code"].files, "debug_output/app_code") # type: ignore
write_files_to_disk(state["test_cases"].test_files, "debug_output/tests") # type: ignore
print("=== Agent 4 done ===\n")


tests = state["test_cases"]
print(f"Generated {len(tests.test_files)} test files") # type: ignore
for tf in tests.test_files: # type: ignore
    print(f"\n--- {tf.filename} (covers: {tf.covers_story_ids}) ---")
    print(tf.content)

print("\nTest dependencies:", tests.test_dependencies) # type: ignore
print("Notes:", tests.notes) # type: ignore

run_result = state["test_run_result"]
print("\n=== Test execution result ===")
print("Success:", run_result["success"]) # type: ignore
print("Exit code:", run_result["exit_code"]) # type: ignore
print("STDOUT:\n", run_result["stdout"]) # type: ignore
print("STDERR:\n", run_result["stderr"]) # type: ignore