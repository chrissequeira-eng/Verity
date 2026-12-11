"""Verity test UI: chat with live progress, human approval, conversations and documents.

Run from the repo root (the API must be running):
    uv run uvicorn verity.api.main:app --port 8000
    uv run streamlit run ui/streamlit_app.py
"""

import requests
import streamlit as st
import os
from api_client import ApiError, VerityClient
from threads_store import load_threads, remove_thread, upsert_thread

NODE_LABELS = {
    "route_question": "Routing the question",
    "retrieve": "Searching the documents",
    "approve_web": "Waiting for web search approval",
    "web_search": "Searching the web",
    "direct_answer": "Replying directly",
    "grade_docs": "Grading the retrieved chunks",
    "generate": "Writing the answer",
    "check_hallucination": "Checking the answer against the sources",
    "rewrite_query": "Rewriting the search query",
    "finalize": "Finishing",
    "abstain": "Declining to answer",
}

EXAMPLES = {
    "Documents": "How many days of annual leave do new employees get?",
    "Direct reply": "Thanks, that was helpful",
    "Not in the documents": "What is the parental leave policy?",
    "Needs the web": "What were the latest AI news headlines today?",
}

st.set_page_config(page_title="Verity", page_icon="🔎", layout="wide")

for key, default in {
    "thread_id": None,
    "messages": [],
    "pending": None,
    "api_status": None,
    "docs": None,
    "last_ingest": None,
    "uploader_key": 0,
}.items():
    st.session_state.setdefault(key, default)


# ------------------------------------------------------------------ helpers
def check_status(client: VerityClient) -> tuple[str, list[str]]:
    try:
        ok, problems = client.ready()
        return ("ready", []) if ok else ("unavailable", problems)
    except requests.RequestException:
        return "unreachable", []


def refresh_documents(client: VerityClient) -> None:
    try:
        st.session_state.docs = client.documents()
    except (requests.RequestException, ApiError):
        st.session_state.docs = None


def start_new_chat() -> None:
    st.session_state.thread_id = None
    st.session_state.messages = []
    st.session_state.pending = None


def open_thread(client: VerityClient, thread_id: str) -> None:
    try:
        data = client.thread(thread_id)
    except (requests.RequestException, ApiError) as exc:
        st.sidebar.error(f"Could not load the thread: {exc}")
        return
    if data is None:
        st.sidebar.warning("That thread was not found on the server.")
        return
    st.session_state.thread_id = thread_id
    st.session_state.messages = [
        {"role": "user" if m["role"] == "human" else "assistant", "content": m["content"]}
        for m in data["messages"]
    ]
    pending = data.get("pending_approval")
    st.session_state.pending = {"thread_id": thread_id, **pending} if pending else None


def render_meta(meta: dict) -> None:
    if meta.get("final_status") == "abstained":
        st.caption(f"🚫 Abstained ({meta.get('abstain_reason')})")
    else:
        st.caption("✅ Answered")
    if not st.session_state.get("show_details", True):
        return
    bits = []
    if meta.get("latency_seconds") is not None:
        bits.append(f"{meta['latency_seconds']}s")
    if meta.get("retry_count"):
        bits.append(f"{meta['retry_count']} rewrite loop(s)")
    if bits:
        st.caption("⏱ " + " · ".join(bits))
    citations = meta.get("citations") or []
    if citations:
        with st.expander(f"Sources ({len(citations)})"):
            for c in citations:
                st.markdown(f"- `{c['source']}` · chunk `{c['chunk_id']}`")
    if meta.get("path"):
        with st.expander("Graph path"):
            st.code(" → ".join(meta["path"]), language=None)


def render_message(msg: dict) -> None:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])
        if msg.get("meta"):
            render_meta(msg["meta"])


def run_events(events, title: str | None) -> None:
    """Show live progress while consuming events, then record the outcome in session state."""
    outcome: dict = {}
    status = st.status("Working…", expanded=True)
    try:
        for event, data in events:
            if event == "thread":
                st.session_state.thread_id = data["thread_id"]
                upsert_thread(data["thread_id"], title)
            elif event == "node":
                label = NODE_LABELS.get(data["node"], data["node"])
                status.write(f"✓ {label}")
                status.update(label=f"{label}…")
            elif event == "approval_required":
                outcome["pending"] = data
            elif event == "final":
                outcome["final"] = data
            elif event == "error":
                outcome["error"] = data
    except ApiError as exc:
        outcome["error"] = {"type": f"HTTP {exc.status}", "message": exc.detail}
    except requests.RequestException as exc:
        outcome["error"] = {"type": type(exc).__name__, "message": str(exc)}

    if "error" in outcome:
        status.update(label="Something went wrong", state="error", expanded=False)
        err = outcome["error"]
        st.session_state.messages.append(
            {"role": "assistant", "content": f"⚠️ {err['type']}: {err['message']}"}
        )
    elif "pending" in outcome:
        status.update(label="Waiting for your approval", state="complete", expanded=False)
        st.session_state.pending = outcome["pending"]
    else:
        status.update(label="Done", state="complete", expanded=False)
        final = outcome.get("final", {})
        st.session_state.messages.append(
            {"role": "assistant", "content": final.get("answer", ""), "meta": final}
        )
    if st.session_state.thread_id:
        upsert_thread(st.session_state.thread_id)


# ------------------------------------------------------------------ sidebar
with st.sidebar:
    st.title("🔎 Verity")
    api_url = st.text_input("API URL", value=os.getenv("VERITY_API_URL", "http://localhost:8000"), key="api_url")
    client = VerityClient(api_url)
    st.caption(f"[Interactive API docs]({client.base_url}/docs)")

    if st.session_state.api_status is None or st.button("Check status"):
        st.session_state.api_status = check_status(client)
    state, problems = st.session_state.api_status
    if state == "ready":
        st.success("API ready")
    elif state == "unavailable":
        st.warning("API up, but not ready: " + ", ".join(problems))
    else:
        st.error("Cannot reach the API. Start it with: uv run uvicorn verity.api.main:app --port 8000")

    st.checkbox("Stream live progress", value=True, key="stream")
    st.checkbox("Show sources and graph path", value=True, key="show_details")

    with st.expander("Try these questions"):
        for label, question in EXAMPLES.items():
            if st.button(label, key=f"ex_{label}", use_container_width=True, help=question):
                st.session_state.queued_prompt = question

    st.divider()
    st.subheader("Conversations")
    if st.button("➕ New chat", use_container_width=True):
        start_new_chat()
    for thread in load_threads():
        tid = thread["thread_id"]
        is_current = tid == st.session_state.thread_id
        cols = st.columns([6, 1])
        if cols[0].button(
            thread["title"][:40],
            key=f"open_{tid}",
            use_container_width=True,
            type="primary" if is_current else "secondary",
            help=tid,
        ):
            open_thread(client, tid)
        if cols[1].button("🗑", key=f"del_{tid}", help="Remove from this list (the server keeps the thread)"):
            remove_thread(tid)
            if is_current:
                start_new_chat()
            st.rerun()
    with st.expander("Open a thread by id"):
        typed_id = st.text_input("Thread id", key="typed_thread_id")
        if st.button("Open", disabled=not typed_id):
            open_thread(client, typed_id.strip())
            upsert_thread(typed_id.strip(), f"Thread {typed_id.strip()[:8]}")

    st.divider()
    st.subheader("Documents")
    uploads = st.file_uploader(
        "Add documents",
        type=["pdf", "md", "markdown", "txt", "html", "htm"],
        accept_multiple_files=True,
        key=f"uploader_{st.session_state.uploader_key}",
    )
    if st.button("Ingest", disabled=not uploads):
        with st.spinner("Chunking and embedding…"):
            try:
                st.session_state.last_ingest = client.ingest(
                    [(f.name, f.getvalue(), f.type) for f in uploads]
                )
                st.session_state.uploader_key += 1
                refresh_documents(client)
            except (requests.RequestException, ApiError) as exc:
                st.session_state.last_ingest = {"error": str(exc)}
        st.rerun()
    result = st.session_state.last_ingest
    if result:
        if "error" in result:
            st.error(result["error"])
        else:
            st.success(f"{result['files_ingested']} file(s), {result['chunks_added']} chunks added")
            for item in result["skipped"]:
                st.warning(f"Skipped {item['source']}: {item['reason']}")

    if st.session_state.docs is None or st.button("Refresh document list"):
        refresh_documents(client)
    docs = st.session_state.docs
    if docs and docs["documents"]:
        st.dataframe(docs["documents"], hide_index=True, use_container_width=True)
        st.caption(f"{docs['total_chunks']} chunks in total")
    else:
        st.caption("No documents ingested yet.")

# ------------------------------------------------------------------ main chat
st.subheader("Chat")
if st.session_state.thread_id:
    st.caption(f"Thread `{st.session_state.thread_id}`")

for msg in st.session_state.messages:
    render_message(msg)

pending = st.session_state.pending
if pending:
    with st.chat_message("assistant"):
        st.warning(
            "**Web search needs your approval**\n\n"
            f"Search query: `{pending['query']}`\n\n"
            "Your question may need outside information. Allow the search?"
        )
        approve_col, reject_col, _ = st.columns([1, 1, 4])
        decision = None
        if approve_col.button("✅ Approve", key="approve_yes"):
            decision = True
        if reject_col.button("❌ Reject", key="approve_no"):
            decision = False
    if decision is not None:
        st.session_state.pending = None
        with st.chat_message("assistant"):
            run_events(
                client.approve_events(pending["thread_id"], decision, st.session_state.stream),
                None,
            )
        st.rerun()

queued = st.session_state.pop("queued_prompt", None)
prompt = st.chat_input("Ask about your documents", disabled=pending is not None) or (
    queued if pending is None else None
)
if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        run_events(
            client.query_events(prompt, st.session_state.thread_id, st.session_state.stream),
            prompt,
        )
    st.rerun()
