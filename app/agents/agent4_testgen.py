import re

from langchain_core.prompts import ChatPromptTemplate

from app.schemas.test_cases import TestCasesOutput
from app.graph.state import PipelineState
from app.llm.client import get_model, get_aws_bedrock
from app.sandbox.executor import run_tests_in_sandbox, validate_python_syntax

SYSTEM_PROMPT = """You are a senior QA engineer. Your job is to write pytest
test cases for approved, generated Python application code.

Rules:
- Write real, executable pytest tests — no placeholder assertions like
  `assert True` or `pass  # TODO`.
- Every test filename MUST start with "test_" so pytest can discover it.
- Import directly from the application's own files (e.g.
  `from business_logic import add_task`) — do not redefine the functions
  you are testing.
- Import syntax MUST be `from <module> import <name>` — module first, then
  the names being imported. Do NOT write `import <name> from <module>`
  (that is invalid Python and will fail).
  Correct:   from business_logic import add_task
  Incorrect: import add_task from business_logic
- Cover the acceptance criteria from the original user stories where
  possible, and record which story IDs each test file covers.
- Do not assume a running server or network access — test functions and
  logic directly, not by making real HTTP requests.
- If something genuinely cannot be tested without infrastructure you don't
  have (e.g. a real database), note this in `notes` rather than writing a
  fake test that always passes.
"""

_SWAPPED_IMPORT_RE = re.compile(
    r"^import\s+([\w.]+(?:\s*,\s*[\w.]+)*)\s+from\s+([\w.]+)\s*$", re.MULTILINE
)

def _fix_swapped_imports(content: str) -> str:
    """Rewrites `import name from module` lines to `from module import name`."""
    return _SWAPPED_IMPORT_RE.sub(r"from \2 import \1", content)

def build_agent4_chain(temp: float = 0.0):
    """Builds the LangChain runnable for Agent 4: code -> test cases."""
    # llm = get_model(agent_name="agent4", temp=temp)
    llm = get_aws_bedrock(temp=temp)
    structured_llm = llm.with_structured_output(TestCasesOutput)

    prompt = ChatPromptTemplate([
        ("system",SYSTEM_PROMPT),
        ("human","Approved user stories (for acceptance criteria):\n\n{user_stories}\n\n"
                  "Generated application code to test:\n\n{generated_code}"),
    ])

    return prompt | structured_llm

def agent4_node(state: PipelineState) -> dict:
    stories = state["user_stories"]
    stories_text = stories.model_dump_json(indent=2) if stories else "{}"

    code = state["generated_code"]
    assert code is not None, "generated_code must exist before Agent 4 can run"
    code_text = code.model_dump_json(indent=2)

    last_error = None
    result = None
    for attempt in range(5):
        try:
            temp = 0.0 if attempt == 0 else min(0.15 + attempt * 0.05, 0.35)
            chain = build_agent4_chain(temp=temp)
            candidate: TestCasesOutput = chain.invoke({
                "user_stories": stories_text,
                "generated_code": code_text,
            }) # type: ignore
            for tf in candidate.test_files:
                tf.content = _fix_swapped_imports(tf.content)
            syntax_errors = validate_python_syntax(candidate.test_files)
            if syntax_errors:
                raise ValueError(f"Generated tests have syntax errors: {syntax_errors}")
            result = candidate
            break
        except Exception as e:
            last_error = e
            print(f"Agent 4 attempt {attempt + 1} failed, retrying...")

    if result is None:
        raise RuntimeError(f"Agent 4 failed after 5 attempts: {last_error}")

    test_run_result = run_tests_in_sandbox(code, result)
    return {
        "test_cases": result,
        "test_cases_review_status": "pending",
        "test_run_result": test_run_result,
    }