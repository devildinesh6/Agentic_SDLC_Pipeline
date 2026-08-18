import streamlit as st
import requests

API_BASE = "http://127.0.0.1:8000"

st.set_page_config(page_title="SDLC Pipeline Reviewer", layout="wide")
st.title("Agentic SDLC Pipeline — Review Dashboard")

if "thread_id" not in st.session_state:
    st.session_state.thread_id = None


def get_state(thread_id):
    resp = requests.get(f"{API_BASE}/pipeline/{thread_id}/state")
    resp.raise_for_status()
    return resp.json()


def submit_review(thread_id, status, feedback):
    resp = requests.post(
        f"{API_BASE}/pipeline/{thread_id}/review",
        json={"status": status, "feedback": feedback or None},
    )
    resp.raise_for_status()
    return resp.json()


# --- Start a new pipeline run ---
with st.sidebar:
    st.header("Start New Run")
    requirements = st.text_area("Raw requirements", height=150)
    if st.button("Start Pipeline", type="primary"):
        with st.spinner("Running Agent 1..."):
            resp = requests.post(f"{API_BASE}/pipeline/start", json={"raw_requirements": requirements})
            resp.raise_for_status()
            st.session_state.thread_id = resp.json()["thread_id"]
        st.rerun()

    st.divider()
    st.header("Resume Existing Run")
    manual_id = st.text_input("Thread ID")
    if st.button("Load"):
        st.session_state.thread_id = manual_id
        st.rerun()


# --- Show current state ---
if not st.session_state.thread_id:
    st.info("Start a new run or load an existing thread ID from the sidebar.")
    st.stop()

st.caption(f"Thread: `{st.session_state.thread_id}`")

try:
    state = get_state(st.session_state.thread_id)
except Exception as e:
    st.error(f"Could not load state: {e}")
    st.stop()

if state["status"] == "finished":
    st.success("Pipeline finished — all stages approved.")
    st.stop()

next_node = state["next_node"]
payload = state["payload"] or {}

st.subheader(f"Awaiting review: `{next_node}`")
st.write(payload.get("message", ""))

# --- Render the payload based on which stage is paused ---
if "user_stories" in payload:
    for s in payload["user_stories"]["stories"]:
        with st.expander(f"[{s['priority'].upper()}] {s['title']}"):
            st.write(f"**As a** {s['as_a']}, **I want** {s['i_want']}, **so that** {s['so_that']}")
            st.write("Acceptance criteria:")
            for ac in s["acceptance_criteria"]:
                st.write(f"- {ac}")

elif "design_doc" in payload:
    doc = payload["design_doc"]
    st.write(doc.get("functional_overview", ""))
    st.write("**Endpoints:**")
    for ep in doc.get("api_endpoints", []):
        st.write(f"- `{ep['method']} {ep['path']}` — {ep.get('descreption', '')}")
    if doc.get("open_questions"):
        st.warning("Open questions:\n" + "\n".join(f"- {q}" for q in doc["open_questions"]))

elif "generated_code" in payload:
    code = payload["generated_code"]
    sandbox = payload.get("sandbox_result")
    if sandbox:
        (st.success if sandbox["success"] else st.error)(
            f"Sandbox run {'succeeded' if sandbox['success'] else 'failed'}"
        )
        if sandbox.get("stderr"):
            st.code(sandbox["stderr"], language="text")
    for f in code["files"]:
        with st.expander(f["filename"]):
            st.code(f["content"], language="python")

elif "test_cases" in payload:
    tests = payload["test_cases"]
    run = payload.get("test_run_result")
    if run:
        (st.success if run["success"] else st.error)(
            f"Test run {'passed' if run['success'] else 'failed'}"
        )
        st.code(run.get("stdout", ""), language="text")
    for tf in tests["test_files"]:
        with st.expander(tf["filename"]):
            st.code(tf["content"], language="python")

elif "test_report" in payload:
    report = payload["test_report"]
    st.metric("Recommendation", report["recommendation"])
    col1, col2, col3 = st.columns(3)
    col1.metric("Total", report["total_tests"])
    col2.metric("Passed", report["passed_count"])
    col3.metric("Failed", report["failed_count"])
    st.write(report["summary"])
    for f in report.get("failures", []):
        st.error(f"**{f['test_name']}**\n\n{f['reason']}\n\n*Likely cause: {f['likely_cause']}*")

else:
    st.json(payload)

# --- Review controls ---
st.divider()
feedback = st.text_input("Feedback (optional, used on reject)")
c1, c2 = st.columns(2)
if c1.button("Approve", type="primary"):
    with st.spinner("Running next stage..."):
        submit_review(st.session_state.thread_id, "approved", feedback)
    st.rerun()
if c2.button("Reject"):
    with st.spinner("Retrying this stage..."):
        submit_review(st.session_state.thread_id, "rejected", feedback)
    st.rerun()