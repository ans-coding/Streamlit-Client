from __future__ import annotations

import csv
import io
import os
from typing import Any

import streamlit as st

import conversational_database_agent as database_agent


st.set_page_config(
    page_title="Chinook Explorer",
    page_icon="🎧",
    layout="wide",
    initial_sidebar_state="expanded",
)

EXAMPLE_QUESTIONS = [
    "Who are the 10 artists with the most albums?",
    "Which countries have generated the most revenue?",
    "What are the five best-selling genres?",
    "Show the customers who spent the most on Rock music.",
]

st.markdown(
    """
    <style>
    .stApp { background: #f7f8fc; }
    [data-testid="stSidebar"] { border-right: 1px solid #e8e9f1; }
    [data-testid="stSidebar"] > div:first-child { background: #fff; }
    .block-container { max-width: 1120px; padding-top: 4.75rem; padding-bottom: 7rem; }
    .eyebrow {
        color: #6c63ff; font-size: .76rem; font-weight: 800;
        letter-spacing: .14em; text-transform: uppercase; margin-bottom: .55rem;
    }
    .hero-title {
        color: #20233a; font-size: clamp(2.15rem, 5vw, 3.65rem); font-weight: 780;
        letter-spacing: -.055em; line-height: 1.02; margin: 0;
    }
    .hero-subtitle { color: #6f7287; font-size: 1.05rem; max-width: 650px; margin: 1rem 0 2rem; }
    .status-pill {
        display: inline-flex; align-items: center; gap: .45rem; color: #16745a;
        background: #eaf8f3; border: 1px solid #cceee2; border-radius: 999px;
        padding: .32rem .65rem; font-size: .78rem; font-weight: 700;
    }
    .status-dot { width: .48rem; height: .48rem; background: #20a77a; border-radius: 50%; }
    .welcome-card {
        background: linear-gradient(135deg, #ffffff 0%, #f2f0ff 100%);
        border: 1px solid #e5e2ff; border-radius: 20px; padding: 1.55rem 1.65rem;
        box-shadow: 0 10px 35px rgba(52, 48, 100, .06); margin: .25rem 0 1.3rem;
    }
    .welcome-card h3 { color: #272a43; margin: 0 0 .4rem; font-size: 1.14rem; }
    .welcome-card p { color: #74778c; margin: 0; line-height: 1.55; }
    [data-testid="stChatMessage"] {
        background: #fff; border: 1px solid #ececf3; border-radius: 16px;
        padding: .25rem .75rem; box-shadow: 0 4px 16px rgba(35, 37, 66, .035);
    }
    [data-testid="stChatInput"] { border-radius: 16px; }
    .result-meta { color: #85889b; font-size: .8rem; margin: -.15rem 0 .65rem; }
    div[data-testid="stButton"] button { border-radius: 12px; min-height: 2.6rem; }
    div[data-testid="stDownloadButton"] button { border-radius: 10px; }
    .sidebar-brand { color: #22253d; font-weight: 800; font-size: 1.08rem; margin-bottom: .15rem; }
    .sidebar-note { color: #87899a; font-size: .82rem; line-height: 1.5; }
    </style>
    """,
    unsafe_allow_html=True,
)


def get_api_key() -> str | None:
    """Read a key without requiring a local secrets file."""
    key = os.getenv("OPENAI_API_KEY")
    if key:
        return key
    try:
        return st.secrets.get("OPENAI_API_KEY")
    except FileNotFoundError:
        return None


def rows_to_csv(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return ""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def render_result(result: dict[str, Any], message_index: int) -> None:
    thought = result.get("thought")
    sql = result.get("sql")
    rows = result.get("rows", [])

    if thought:
        st.markdown(thought)

    if sql is None:
        st.info("Try asking about artists, albums, customers, invoices, or tracks.")
        return

    if rows:
        count = len(rows)
        st.markdown(
            f'<div class="result-meta">{count:,} row{"s" if count != 1 else ""} returned</div>',
            unsafe_allow_html=True,
        )
        st.dataframe(rows, width="stretch", hide_index=True)
        st.download_button(
            "Download CSV",
            rows_to_csv(rows),
            file_name=f"chinook-result-{message_index + 1}.csv",
            mime="text/csv",
            key=f"download-{message_index}",
        )
    else:
        st.info("The query ran successfully but returned no matching rows.")

    with st.expander("View generated SQL"):
        st.code(sql, language="sql")


if "messages" not in st.session_state:
    st.session_state.messages = []

with st.sidebar:
    st.markdown('<div class="sidebar-brand">🎧 Chinook Explorer</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sidebar-note">Ask the music-store database questions in everyday language.</div>',
        unsafe_allow_html=True,
    )
    st.divider()
    st.markdown("**Connection**")
    if get_api_key():
        st.markdown(
            '<div class="status-pill"><span class="status-dot"></span>Agent ready</div>',
            unsafe_allow_html=True,
        )
    else:
        st.warning("Add `OPENAI_API_KEY` to Streamlit secrets or your environment.")

    st.divider()
    st.markdown("**This database includes**")
    st.caption("Artists · albums · tracks · genres · playlists · customers · invoices")
    st.write("")
    if st.button("Clear conversation", width="stretch", disabled=not st.session_state.messages):
        st.session_state.messages = []
        st.rerun()

st.markdown('<div class="eyebrow">Conversational database agent</div>', unsafe_allow_html=True)
st.markdown('<h1 class="hero-title">Ask your music data.</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="hero-subtitle">Explore the Chinook catalog and sales data without writing SQL. '
    "Ask a question, inspect the generated query, and export the answer.</p>",
    unsafe_allow_html=True,
)

if not st.session_state.messages:
    st.markdown(
        """
        <div class="welcome-card">
          <h3>Start with a question</h3>
          <p>I’ll translate it into a safe, read-only SQL query and show you the result.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    st.caption("TRY AN EXAMPLE")
    columns = st.columns(2)
    for index, example in enumerate(EXAMPLE_QUESTIONS):
        if columns[index % 2].button(example, key=f"example-{index}", width="stretch"):
            st.session_state.pending_question = example
            st.rerun()

for index, message in enumerate(st.session_state.messages):
    with st.chat_message(message["role"]):
        if message["role"] == "user":
            st.markdown(message["content"])
        elif message.get("error"):
            st.error(message["error"])
        else:
            render_result(message["result"], index)

typed_question = st.chat_input("Ask about the Chinook music database…")
question = typed_question or st.session_state.pop("pending_question", None)

if question:
    st.session_state.messages.append({"role": "user", "content": question})
    with st.spinner("Turning your question into SQL…"):
        try:
            result = database_agent.ask_database(question, api_key=get_api_key())
            assistant_message = {"role": "assistant", "result": result}
        except Exception as error:
            friendly_error = str(error) or "Something went wrong while querying the database."
            assistant_message = {"role": "assistant", "error": friendly_error}

    st.session_state.messages.append(assistant_message)
    # Refresh the full page so sidebar controls reflect the new history state.
    st.rerun()
