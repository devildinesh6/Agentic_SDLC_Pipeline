from pydantic import BaseModel, Field
from typing import Literal

class TestFailure(BaseModel):
    """A single failing test, summarized for human review"""
    test_name: str = Field(description="Full test identifier, e.g. 'test_auth.py::test_login")
    reason: str = Field(description="Concise explanation of why it failed")
    likely_cause: str = Field(description="Best-guess root cause, e.g. 'missing import' or 'logic error in business_logic.py")

class TestReportOutput(BaseModel):
    """The Full structured of Agent 5."""
    overall_status: Literal["all_passed", "partial_pass", "all_failed", "collection_error"] = Field(description="High-level verdict on the test run")
    total_tests: int = Field(description="Total number of tests collected")
    passed_count: int = Field(description="Number of tests that passed")
    failed_count: int = Field(description="Number of tests that failed")
    summary: str = Field(description="Plain-language summary of the results, understandable by a ""non-technical stakeholder")
    failures: list[TestFailure] = Field(default_factory=list,description="Details for each failing test, if any") # type: ignore
    recommendation: Literal["ready_to_ship", "needs_fixes", "needs_regeneration"] = Field(
        description="Overall recommendation: ready_to_ship if all passed, "
                    "needs_fixes for a small number of fixable issues, "
                    "needs_regeneration if failures suggest deeper design problems")