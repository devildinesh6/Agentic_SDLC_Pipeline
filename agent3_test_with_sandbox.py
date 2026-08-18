from app.agents.agent1_requirements import agent1_node
from app.agents.agent2_design import agent2_node
from app.agents.agent3_codegen import agent3_node
from app.sandbox.executor import run_generated_code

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
print(f"Generated {len(code.files)} files, entry point: {code.entry_point}\n")

print("=== Running generated code in sandbox ===")
result = run_generated_code(code)

print("SUCCESS:", result["success"])
print("EXIT CODE:", result["exit_code"])
print("STDOUT:\n", result["stdout"])
print("STDERR:\n", result["stderr"])