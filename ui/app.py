"""
ui/app.py — the DocuMind web interface (Streamlit).

Run (with the API already running):   streamlit run ui/app.py
Then open http://localhost:8501

Simple idea:
    Streamlit turns a Python script into a web page. No HTML/JavaScript needed.
    Every click re-runs this script from top to bottom; `st.session_state` remembers
    things between re-runs (login token, chat messages...).

This UI is a "frontend": it does NO AI work itself. It only calls the FastAPI
backend over HTTP — exactly how a real React/mobile app would talk to our API.
"""

import os
import sys
from pathlib import Path

import httpx
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))  # so "app" can be imported
from app.config import settings  # noqa: E402

API = os.getenv("API_URL", settings.api_url)

st.set_page_config(page_title="DocuMind", page_icon="🧠", layout="wide")

AGENT_LABELS = {
    "rag_agent": "🔎 RAG agent (searched documents)",
    "sql_agent": "🔢 SQL agent (queried database)",
    "summarizer_agent": "📝 Summarizer agent",
    "general": "💬 General",
    "guardrail": "🛡️ Guardrail (blocked)",
}


# ---------------------------------------------------------------
# Talking to the API
# ---------------------------------------------------------------


def api(method: str, path: str, **kwargs):
    headers = {"Authorization": f"Bearer {st.session_state.token}"} if "token" in st.session_state else {}
    try:
        r = httpx.request(method, f"{API}{path}", headers=headers, timeout=180, **kwargs)
    except httpx.ConnectError:
        st.error(f"❌ Can't reach the API at {API}. Is it running?  →  uvicorn app.api.main:app")
        st.stop()
    if r.status_code == 401 and path != "/auth/token":
        st.session_state.pop("token", None)
        st.rerun()
    if r.status_code >= 400:
        st.error(f"Error {r.status_code}: {r.json().get('detail', r.text)}")
        return None
    return r.json()


# ---------------------------------------------------------------
# Login
# ---------------------------------------------------------------

if "token" not in st.session_state:
    st.title("🧠 DocuMind")
    st.caption("Multi-agent AI assistant for business documents")
    with st.form("login"):
        username = st.text_input("Username", value=settings.demo_username)
        password = st.text_input("Password", value=settings.demo_password, type="password")
        if st.form_submit_button("Log in", type="primary"):
            result = api("POST", "/auth/token", data={"username": username, "password": password})
            if result:
                st.session_state.token = result["access_token"]
                st.rerun()
    st.stop()

# ---------------------------------------------------------------
# Main page
# ---------------------------------------------------------------

st.title("🧠 DocuMind")
chat_tab, docs_tab, invoices_tab = st.tabs(["💬 Chat", "📄 Documents", "📊 Invoices"])

# ---------- Chat ----------
with chat_tab:
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("thread_id", None)

    col1, col2 = st.columns([5, 1])
    col1.caption("Try: *What is the total of unpaid invoices?* · *How many sick leaves do we get?* · "
                 "*Summarize the CloudNet contract* · *Which of them is due first?*")
    if col2.button("🧹 New chat"):
        st.session_state.messages, st.session_state.thread_id = [], None
        st.rerun()

    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg.get("agent"):
                st.caption(AGENT_LABELS.get(msg["agent"], msg["agent"]))

    if question := st.chat_input("Ask about your documents..."):
        st.session_state.messages.append({"role": "user", "content": question})
        with st.chat_message("user"):
            st.markdown(question)
        with st.chat_message("assistant"):
            with st.spinner("Thinking... (supervisor is picking an agent)"):
                result = api("POST", "/chat", json={"message": question, "thread_id": st.session_state.thread_id})
            if result:
                st.session_state.thread_id = result["thread_id"]  # keep the same conversation = memory
                st.markdown(result["answer"])
                st.caption(AGENT_LABELS.get(result["agent"], result["agent"]))
                st.session_state.messages.append(
                    {"role": "assistant", "content": result["answer"], "agent": result["agent"]})

# ---------- Documents ----------
with docs_tab:
    st.subheader("Upload a document")
    uploaded = st.file_uploader("PDF, image (scanned) or .txt", type=["pdf", "png", "jpg", "jpeg", "txt"])
    if uploaded and st.button("🚀 Process document", type="primary"):
        with st.spinner("Reading → classifying → extracting → indexing..."):
            result = api("POST", "/documents", files={"file": (uploaded.name, uploaded.getvalue())})
        if result:
            if result["status"] == "ready":
                st.success(f"✅ {result['filename']} is ready!")
            elif result["status"] == "pending_approval":
                st.warning(f"⏸️ {result['filename']} needs approval (high-value invoice). See below.")
            else:
                st.error(f"❌ Failed: {result.get('error')}")

    docs = api("GET", "/documents") or []

    # Human-in-the-loop: documents waiting for a decision
    pending = [d for d in docs if d["status"] == "pending_approval"]
    if pending:
        st.subheader("⏸️ Waiting for your approval")
        for d in pending:
            detail = api("GET", f"/documents/{d['id']}") or {}
            with st.container(border=True):
                st.markdown(f"**{d['filename']}** — the workflow paused because the amount is above the limit.")
                st.json(detail.get("extracted_data") or {})
                c1, c2, _ = st.columns([1, 1, 4])
                if c1.button("✅ Approve", key=f"ok{d['id']}"):
                    api("POST", f"/documents/{d['id']}/review", json={"approved": True})
                    st.rerun()
                if c2.button("❌ Reject", key=f"no{d['id']}"):
                    api("POST", f"/documents/{d['id']}/review", json={"approved": False})
                    st.rerun()

    st.subheader(f"All documents ({len(docs)})")
    icons = {"ready": "✅ ready", "pending_approval": "⏸️ pending", "rejected": "❌ rejected",
             "failed": "⚠️ failed", "processing": "⏳ processing"}
    for d in docs:
        with st.expander(f"{icons.get(d['status'], d['status'])} · **{d['filename']}** · {d['doc_type'] or '?'} "
                         f"(classified by {d['classified_by'] or '?'})"):
            detail = api("GET", f"/documents/{d['id']}") or {}
            st.markdown("**Extracted data** (by the LLM, structured output):")
            st.json(detail.get("extracted_data") or {})
            st.markdown("**Text** (first 1500 characters):")
            st.text((detail.get("text") or "")[:1500])
            if st.button("🗑️ Delete", key=f"del{d['id']}"):
                api("DELETE", f"/documents/{d['id']}")
                st.rerun()

    if not docs:
        st.info("No documents yet. Upload one above, or run:  python -m scripts.load_samples")

# ---------- Invoices ----------
with invoices_tab:
    invoices = api("GET", "/invoices") or []
    if invoices:
        df = pd.DataFrame(invoices)
        unpaid = df[df["status"] == "unpaid"]["amount"].sum()
        c1, c2, c3 = st.columns(3)
        c1.metric("Invoices", len(df))
        c2.metric("Total amount", f"INR {df['amount'].sum():,.0f}")
        c3.metric("Unpaid", f"INR {unpaid:,.0f}")
        st.dataframe(df, width="stretch", hide_index=True)
        st.caption("This table is what the 🔢 SQL agent queries when you ask number questions in the chat.")
    else:
        st.info("No invoices yet.")
