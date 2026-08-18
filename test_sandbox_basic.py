from app.schemas.generated_code import GeneratedCodeOutput, GeneratedFile
from app.schemas.test_cases import TestCasesOutput, TestFile
from app.sandbox.executor import run_tests_in_sandbox

app_code = GeneratedCodeOutput(
    files=[
        GeneratedFile(
            filename="calculator.py",
            content="def add(a, b):\n    return a + b\n",
            purpose="A trivial function to test against",
        )
    ],
    entry_point="calculator.py",
    dependencies=[],
    setup_notes=[],
)

tests = TestCasesOutput(
    test_files=[
        TestFile(
            filename="test_calculator.py",
            content=(
                "from calculator import add\n\n"
                "def test_add():\n"
                "    assert add(2, 3) == 5\n"
            ),
            covers_story_ids=[],
        )
    ],
    test_dependencies=[],
    notes=[],
)

result = run_tests_in_sandbox(app_code, tests)
print("SUCCESS:", result["success"])
print("EXIT CODE:", result["exit_code"])
print("STDOUT:\n", result["stdout"])
print("STDERR:\n", result["stderr"])