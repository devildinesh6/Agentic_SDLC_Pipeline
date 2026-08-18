from langchain_core.prompts import ChatPromptTemplate

from app.schemas.test_report import TestReportOutput
from app.llm.client import get_aws_bedrock, get_model
from app.graph.state import PipelineState

SYSTEM_PROMPT = """You are a senior QA lead. Your job is to read the raw
output of a pytest test run and produce a clear, structured report for a
human reviewer who has NOT read the raw output themselves.

Rules:
- Base every number (total_tests, passed_count, failed_count) strictly on
  what the pytest output actually shows — do not estimate or round.
- If pytest output shows a collection error (tests never ran at all because
  of an import/syntax error), set overall_status to "collection_error" and
  total_tests/passed_count/failed_count to 0, since no tests were actually
  executed.
- For each failure, extract the real error message as `reason`, and give
  your own best interpretation of the root cause as `likely_cause` — these
  should be different: reason is what pytest said, likely_cause is your
  diagnosis.
- Write the summary in plain language a non-technical stakeholder could
  understand — avoid pytest jargon like "collected", "traceback", "fixture".
- Choose recommendation based on severity: a single small, obviously
  fixable issue (like a missing import) is needs_fixes; failures caused by
  fundamentally wrong logic or missing functionality suggest
  needs_regeneration; zero failures is ready_to_ship.
"""
def build_agent5_chain(temp: float = (0.2)):
    llm = get_aws_bedrock(temp=temp)
    structured_llm = llm.with_structured_output(TestReportOutput)

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human","Raw pytest output:\n\n{test_output}\n\n"
                  "Test execution succeeded (exit code 0): {success}"),
    ])

    return prompt | structured_llm

def agent5_node(state: PipelineState) -> dict:
    """
    LangGraph node function for Agent 5.
    Reads test_run_result from state, returns a structured report.
    """
    run_result = state["test_run_result"]
    test_output = run_result["stdout"] if run_result else "(no test output available)"
    success = run_result["success"] if run_result else False

    last_error = None
    result = None
    for attempt in range(3):
        try:
            temp = 0.0 if attempt == 0 else 0.3
            chain = build_agent5_chain(temp=temp)
            result = chain.invoke({
                "test_output": test_output,
                "success": success,
            })
            break
        except Exception as e:
            last_error = e
            print(f"Agent 5 attempt {attempt + 1} failed, retrying...")

    if result is None:
        raise RuntimeError(f"Agent 5 failed after 3 attempts: {last_error}")

    return {
        "test_report": result,
        "test_report_review_status": "pending",
    }