from pydantic import BaseModel, Field

class TestFile(BaseModel):
    """A single generated pytest test file."""
    filename: str = Field(description="Test file name, e.g. 'test_business_logic.py'.""Must starts with 'test_' for pytest to descover it.")
    content: str = Field(description="Full pytest test code for this file")
    covers_story_ids: list[str] = Field(default_factory=list, description="IDs of user stories this test files provides coverage for")

class TestCasesOutput(BaseModel):
    """The full structured output of Agent 4."""
    test_files: list[TestFile] = Field(description="All generated pytest test files")
    test_dependencies: list[str] = Field(default_factory=list, description="Additional pip packages needed to run the tests""beyond the app's own dependencies, e.g. ['pytest', 'httpx']")
    notes: list[str] = Field(default_factory=list, description="Any assemption that how to test the code, or thinking that couldn't be tested and why")