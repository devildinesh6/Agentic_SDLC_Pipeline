from langchain_core.prompts import ChatPromptTemplate

from app.schemas.user_stories import UserStoriesOutput
from app.graph.state import PipelineState
from app.llm.client import get_model

SYSTEM_PROMPT = """You are a senior business analyst. Your job is to convert
raw software requirements into clear, testable user stories.

Rules:
- Each story must follow "As a ___, I want ___, so that ___" structure.
- Every story must have at least 2 concrete, testable acceptance criteria.
- Do not invent features not implied by the requirements.
- If requirements are ambiguous, make a reasonable assumption and record it
  in the assumptions list — do not silently guess.
- Assign priority based on how central the story is to the stated requirements.
"""

def build_agent1_chain(temp: float = 0.2):
    """Builds the LangChain Agent1 : requiremetns -> user stories. """
    
    llm = get_model(agent_name="agent1", temp=temp)
    structured_llm = llm.with_structured_output(UserStoriesOutput)

    prompt = ChatPromptTemplate.from_messages([
        ("system",SYSTEM_PROMPT),
        ("human", "Requirements:\n\n{requirements}"),
    ])

    return prompt | structured_llm


def agent1_node(state: PipelineState) -> dict:
    """ 
    LangGraph node for Agent 1. 
    Reads raw_requirement for state, returns updates to merge back in.
    """
    last_error = None
    result = None
    for attempt in range(3):
        try:
            temp = 0.2 if attempt == 0 else 0.4
            chain = build_agent1_chain(temp) # type: ignore
            result = chain.invoke({"requirements": state["raw_requirements"]})
            break
        except Exception as e:
            last_error = e
            print(f"Agent 1 attempt {attempt + 1} failed, retrying...")

    if result is None:
        raise RuntimeError(f"Agent 1 failed after 3 attempts: {last_error}")

    
    return {
        "user_stories":result,
        "user_stories_review_status": "pending"
    }