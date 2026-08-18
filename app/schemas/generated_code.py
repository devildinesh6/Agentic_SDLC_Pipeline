from pydantic import BaseModel, Field

class GeneratedFile(BaseModel):
    """A single generated source file."""
    filename: str = Field(description="Relative file path, e.g. 'app/models.py' or 'main.py' ")
    content: str = Field(description="Full source code content of this file")
    purpose: str = Field(description="One-line explanation of what this file dose")

class GeneratedCodeOutput(BaseModel):
    """The full structured output of Agent 3."""
    files: list[GeneratedFile] = Field(description="All generated source files that together implement""the approved design")
    entry_point: str = Field(description="Which filesnames should be run/imported first to start the applications, e.g. 'main.py' ")
    dependencies: list[str] = Field(default_factory=list,description="External pip package required, e.g. ['fastapi','sqlalchemy']")
    setup_notes: list[str] = Field(default_factory=list,description="Any manyal setup needed beyond pip install, e.g. 'required DATABASE_URL environmant variable' ")
