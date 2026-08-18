import os
from app.schemas.generated_code import GeneratedCodeOutput, GeneratedFile
from app.schemas.test_cases import TestCasesOutput, TestFile
from app.sandbox.executor import run_tests_in_sandbox


def load_files(folder: str):
    files = []
    for filename in os.listdir(folder):
        path = os.path.join(folder, filename)
        if os.path.isfile(path):
            with open(path, "r", encoding="utf-8") as f:
                content = f.read()
            files.append((filename, content))
    return files


app_files = load_files("debug_output/app_code")
test_files = load_files("debug_output/tests")

code = GeneratedCodeOutput(
    files=[GeneratedFile(filename=fn, content=c, purpose="") for fn, c in app_files],
    entry_point="main.py",
    dependencies=[],
    setup_notes=[],
)

tests = TestCasesOutput(
    test_files=[TestFile(filename=fn, content=c, covers_story_ids=[]) for fn, c in test_files],
    test_dependencies=[],
    notes=[],
)

result = run_tests_in_sandbox(code, tests)

print("SUCCESS:", result["success"])
print("EXIT CODE:", result["exit_code"])
print("STDOUT:\n", result["stdout"])
print("STDERR:\n", result["stderr"])