from langchain_core.prompts import ChatPromptTemplate

from app.schemas.design_doc import DesignDocOutput
from app.graph.state import PipelineState
from app.llm.client import get_model

SYSTEM_PROMPT = """You are a senior software architect. Your job is to turn
approved user stories into a functional and technical design document.

Rules:
- Base every part of the design directly on the given user stories — do not
  invent features not implied by them.
- Every API endpoint must reference which user story ID(s) it fulfills.
- Keep the data model minimal — only entities actually needed by the stories.
- If a technical decision is genuinely ambiguous (e.g. auth strategy, storage
  choice), do not silently guess — record it in open_questions instead.
- The functional_overview should be understandable by a non-technical reader.
"""

def build_agent2_chain(temp: float = 0.2):
    """Builds the LangChain runnable for Agent 1: requirements -> user stories."""
    llm = get_model(agent_name="agent1", temp=temp)
    structured_llm = llm.with_structured_output(DesignDocOutput)

    prompt = ChatPromptTemplate.from_messages([
        ('system', SYSTEM_PROMPT),
        ('human','Approved user stories:\n\n{user_stories}'),
    ])

    return prompt | structured_llm

def agent2_node(state: PipelineState) -> dict:
    """
    LangGraph node function for Agent 2.
    Reads user_stories from state, returns updates to merge back in.
    """

    stories = state['user_stories']
    stories_text = stories.model_dump_json(indent=2) if stories else {}
    last_error = None
    result = None
    for attempt in range(3):
        try:
            temp = 0.0 if attempt == 0 else 0.3
            chain = build_agent2_chain(temp) # type: ignore
            result = chain.invoke({"user_stories": stories_text})
            break
        except Exception as e:
            last_error = e
            print(f"Agent 2 attempt {attempt + 1} failed, retrying...")

    if result is None:
        raise RuntimeError(f"Agent 2 failed after 3 attempts: {last_error}")

    return {
        "design_doc": result,
        "design_doc_review_status": "pending",
    }