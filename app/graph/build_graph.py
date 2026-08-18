import os
from dotenv import load_dotenv
from psycopg import Connection
from psycopg.rows import dict_row, DictRow
from langgraph.graph import START, END, StateGraph
from langgraph.checkpoint.postgres import PostgresSaver
from langgraph.types import interrupt, Command
from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer

from app.graph.state import PipelineState
from app.agents.agent1_requirements import agent1_node
from app.agents.agent2_design import agent2_node
from app.agents.agent3_codegen import agent3_node
from app.agents.agent4_testgen import agent4_node
from app.agents.agent5_testreport import agent5_node

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")
assert DATABASE_URL, "DATABASE_URL is not set - check your .env file"

def make_review_gate(output_key: str, status_key: str, message: str):
    """
    Factory that builds a review-gate node for any pipeline stage.

    output_key  -> the state field holding this stage's structured output
                   (e.g. "user_stories", "design_doc")
    status_key  -> the state field to write the human's decision into
                   (e.g. "user_stories_review_status")
    message     -> shown to the human reviewer, explaining what's being reviewed
    """
    def review_gate(state: PipelineState) -> dict:
        output_obj = state.get(output_key)
        payload = output_obj.model_dump() if output_obj else {}

        decision = interrupt({
            "message": message,
            output_key: payload,
        })

        return {
            status_key: decision["status"],
            "human_feedback": decision.get("feedback"),
        }
    return review_gate

def route_after_stories_review(state: PipelineState) -> str:
    """Decide what happens after a human reviews the user stories"""
    status = state["user_stories_review_status"]
    if status in ("approved", "edited"):
        return "to_agent2"
    return "retry_agent1"

def route_after_design_review(state: PipelineState) -> str:
    """Decide what happens after a human reviews the design doc"""
    status = state["design_doc_review_status"]
    if status in ("approved","edited"):
        return "to_agent3"
    return "retry_agent2"

def route_after_code_review(state: PipelineState) -> str:
    """Decide what happens after a human review the generated code"""
    status = state["generated_code_review_status"]
    if status in ("approved","edited"):
        return "to_agent4"
    return "retry_agent3"

def route_after_tests_review(state: PipelineState) -> str:
    """Decide what happens after a human reviews the generated tests."""
    status = state["test_cases_review_status"]
    if status in ("approved", "edited"):
        return "to_agent5"
    return "retry_agent4"


def route_after_report_review(state: PipelineState) -> str:
    """Decide what happens after a human reviews the final test report."""
    status = state["test_report_review_status"]
    if status in ("approved", "edited"):
        return "finish"
    return "retry_agent5"

def build_graph():
    builder = StateGraph(PipelineState)

    builder.add_node("agent1",agent1_node)
    builder.add_node("review_stories",make_review_gate("user_stories","user_stories_review_status","Please review the user stories."),)

    builder.add_node("agent2",agent2_node)
    builder.add_node("review_design",make_review_gate("design_doc","design_doc_review_status","Please review the design document."),)

    builder.add_node("agent3",agent3_node)
    builder.add_node("review_code",make_review_gate("generated_code","generated_code_review_status","Please review the generated code and sandbox results."))

    builder.add_node("agent4", agent4_node)
    builder.add_node("review_tests",make_review_gate("test_cases", "test_cases_review_status","Please review the generated tests and their results."))

    builder.add_node("agent5", agent5_node)
    builder.add_node("review_report",make_review_gate("test_report", "test_report_review_status","Please review the final test report."))

    # --- Edges ---
    builder.add_edge(START,"agent1")
    builder.add_edge("agent1","review_stories")

    builder.add_conditional_edges(
        "review_stories",route_after_stories_review,{
            "to_agent2": "agent2",
            "retry_agent1": "agent1"
        },
    )

    builder.add_edge("agent2","review_design")

    builder.add_conditional_edges(
        "review_design", route_after_design_review,{
            "to_agent3": "agent3",
            "retry_agent2": "agent2",
        },
    )

    builder.add_edge("agent3","review_code")

    builder.add_conditional_edges(
        "review_code", route_after_code_review, {
            "to_agent4":"agent4",
            "retry_agent3": "agent3"
        }
    )

    builder.add_edge("agent4", "review_tests")

    builder.add_conditional_edges(
        "review_tests", route_after_tests_review, {
            "to_agent5": "agent5",
            "retry_agent4": "agent4",
        },
    )

    builder.add_edge("agent5", "review_report")

    builder.add_conditional_edges(
        "review_report", route_after_report_review, {
            "finish": END,
            "retry_agent5": "agent5",
        },
    )

    # --- checkpointer ---
    conn: Connection[DictRow] = Connection.connect(
        DATABASE_URL, autocommit=True, row_factory=dict_row # type: ignore
    )

    serde = JsonPlusSerializer(
        allowed_msgpack_modules=[
            ("app.schemas.user_stories", "UserStoriesOutput"),
            ("app.schemas.design_doc", "DesignDocOutput"),
            ("app.schemas.generated_code","GeneratedCodeOutput")
        ]
    )


    checkpointer = PostgresSaver(conn, serde=serde)
    checkpointer.setup()

    graph = builder.compile(checkpointer=checkpointer)
    return graph