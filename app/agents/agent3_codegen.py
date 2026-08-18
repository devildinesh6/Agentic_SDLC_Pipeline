import re

from langchain_core.prompts import ChatPromptTemplate

from app.schemas.generated_code import GeneratedCodeOutput
from app.graph.state import PipelineState
from app.llm.client import get_model
from app.sandbox.executor import run_generated_code, validate_python_syntax

SYSTEM_PROMPT = """You are a senior Python backend engineer. Your job is to
turn an approved technical design document into modular, production-grade
Python code.

Rules:
- Generate multiple small files, not one large file. Separate concerns:
  models, routes/endpoints, business logic, and an entry point file.
- Every file must contain complete, syntactically valid Python code — no
  placeholders like "# TODO: implement this" or "pass  # fill in later".
- Implement every API endpoint listed in the design's api_endpoints.
- Implement every entity in the design's data_model as a real class
  (e.g. a Pydantic model or dataclass).
- Use only standard library plus the packages you list in dependencies.
  Do not assume a database server is running — use an in-memory store
  (a plain Python dict) unless the design explicitly requires persistence.
- The entry_point field must contain ONLY the filename, e.g. "main.py" —
  never include the word "python" or any command in that field.
- The entry_point value MUST exactly match the filename of one of the files
  you generate in the files list. Do not invent a different name.
- The entry_point file must be runnable on its own with `python <entry_point>`
  and should not require any interactive input to start.
- If a design decision is ambiguous, make the simplest reasonable choice
  and note it in setup_notes rather than leaving code incomplete.
- Each import statement MUST be on its own line. Never concatenate two
  import statements onto one line.
  Correct:   from typing import Optional
             from models import User
  Incorrect: from typing import Optional from models import User
"""

_MERGED_IMPORT_RE = re.compile(
    r"^(from\s+[\w.]+\s+import\s+[\w, ]+?)\s+(from\s+[\w.]+\s+import\s)",
    re.MULTILINE,
)

def _split_merged_imports(content: str) -> str:
    """
    Splits multiple `from X import Y` statements that got concatenated onto
    a single line (e.g. `from typing import Optional from models import User`)
    back into separate lines.
    """
    prev = None
    while prev != content:
        prev = content
        content = _MERGED_IMPORT_RE.sub(r"\1\n\2", content)
    return content

def build_agent3_chain(temp: float = 0.0):
    """Builds the LangChain runnable for Agent 3: design doc -> generated code."""
    llm = get_model(agent_name="agent3", temp=temp)
    structured_llm = llm.with_structured_output(GeneratedCodeOutput)

    prompt = ChatPromptTemplate.from_messages([
        ("system", SYSTEM_PROMPT),
        ("human", "Approved design document:\n\n{design_doc}"),
    ])

    return prompt | structured_llm


def agent3_node(state: PipelineState) -> dict:
    """
    LangGraph node function for Agent 3.
    Reads design_doc from state, returns updates to merge back in.
    """
    design = state["design_doc"]
    design_text = design.model_dump_json(indent=2) if design else "{}"

    last_error = None
    result = None
    for attempt in range(3):
        try:
            temp = 0.0 if attempt == 0 else 0.3
            chain = build_agent3_chain(temp=temp)
            result = chain.invoke({"design_doc": design_text})
            for f in result.files: # type: ignore
                f.content = _split_merged_imports(f.content)
            break
        except Exception as e:
            last_error = e
            print(f"Agent 3 attempt {attempt + 1} failed, retrying...")

    if result is None:
        raise RuntimeError(f"Agent 3 failed after 3 attempts: {last_error}")

    sandbox_result = run_generated_code(result) # type: ignore

    return {
        "generated_code": result,
        "generated_code_review_status": "pending",
        "sandbox_result": sandbox_result,
    }
