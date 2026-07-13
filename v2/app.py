from __future__ import annotations

import csv
import html
import io
from typing import Any

import streamlit as st

from a2a_client import (
    AgentEndpoint,
    discover_agents_sync,
    load_registry,
    send_message_sync,
)


st.set_page_config(
    page_title="Agent Workspace",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .stApp { background: #f6f7fb; }
    [data-testid="stSidebar"] { border-right: 1px solid #e3e5ed; }
    [data-testid="stSidebar"] > div:first-child { background: #fff; }
    .block-container { max-width: 1120px; padding-top: 4.5rem; padding-bottom: 7rem; }
    .eyebrow { color:#6658e8; font-size:.75rem; font-weight:800; letter-spacing:.14em; text-transform:uppercase; }
    .hero { color:#20233a; font-size:clamp(2.1rem,5vw,3.5rem); font-weight:780; letter-spacing:-.05em; line-height:1.05; margin:.65rem 0; }
    .subtitle { color:#707487; max-width:680px; font-size:1.05rem; margin-bottom:1.8rem; }
    .agent-card { background:linear-gradient(135deg,#fff 0%,#f0eeff 100%); border:1px solid #e1defb; border-radius:18px; padding:1.3rem 1.5rem; margin:.5rem 0 1.3rem; }
    .agent-card h3 { margin:0 0 .35rem; color:#282b45; }
    .agent-card p { margin:0; color:#75788b; }
    .pill { display:inline-flex; align-items:center; gap:.42rem; border-radius:999px; padding:.3rem .62rem; font-size:.76rem; font-weight:750; }
    .online { background:#e8f8f1; color:#147154; border:1px solid #c9ecdd; }
    .offline { background:#fff0ef; color:#a73f38; border:1px solid #f2d1ce; }
    [data-testid="stChatMessage"] { background:#fff; border:1px solid #e9eaf1; border-radius:16px; padding:.2rem .75rem; }
    div[data-testid="stButton"] button, div[data-testid="stDownloadButton"] button { border-radius:11px; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_data(ttl=15, show_spinner=False)
def discover_configured_agents(endpoints: tuple[AgentEndpoint, ...]) -> list[dict[str, Any]]:
    return discover_agents_sync(list(endpoints))


def rows_to_csv(rows: list[dict[str, Any]]) -> str:
    if not rows:
        return ""
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0].keys()))
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def render_response(response: dict[str, Any], key: str) -> None:
    payload = response["payload"]
    if payload.get("error"):
        st.error(payload["error"])
    elif "rows" in payload:
        if payload.get("thought"):
            st.markdown(payload["thought"])
        rows = payload.get("rows", [])
        if rows:
            st.caption(f"{len(rows):,} row{'s' if len(rows) != 1 else ''} returned")
            st.dataframe(rows, width="stretch", hide_index=True)
            st.download_button(
                "Download CSV",
                rows_to_csv(rows),
                file_name="agent-result.csv",
                mime="text/csv",
                key=f"download-{key}",
            )
        else:
            st.info("The query completed but returned no rows.")
        if payload.get("sql"):
            with st.expander("View generated SQL"):
                st.code(payload["sql"], language="sql")
    else:
        st.markdown(str(payload.get("answer", response["raw_text"])))

    with st.expander("A2A details"):
        st.caption(f"{response['protocol']} · {response['agent_url']}")


endpoints = tuple(load_registry())
agents = discover_configured_agents(endpoints)
if not agents:
    st.error("No agents are configured in agents.toml.")
    st.stop()

if "histories" not in st.session_state:
    st.session_state.histories = {}

with st.sidebar:
    st.markdown("### ◈ Agent Workspace")
    st.caption("Discover and talk to independent A2A agents.")
    st.divider()
    selected_id = st.selectbox(
        "Active agent",
        options=[agent["id"] for agent in agents],
        format_func=lambda agent_id: next(
            agent["name"] for agent in agents if agent["id"] == agent_id
        ),
    )
    selected = next(agent for agent in agents if agent["id"] == selected_id)
    if selected["online"]:
        st.markdown('<span class="pill online">● A2A connected</span>', unsafe_allow_html=True)
    else:
        st.markdown('<span class="pill offline">● Agent offline</span>', unsafe_allow_html=True)
        st.caption("Start the agent server, then refresh discovery.")

    if st.button("Refresh discovery", width="stretch"):
        discover_configured_agents.clear()
        st.rerun()

    history = st.session_state.histories.setdefault(selected_id, [])
    if st.button("Clear this conversation", width="stretch", disabled=not history):
        st.session_state.histories[selected_id] = []
        st.rerun()

card = selected.get("card") or {}
agent_name = card.get("name", selected["name"])
description = card.get("description", selected["description"])
safe_agent_name = html.escape(agent_name)
safe_description = html.escape(description)

st.markdown('<div class="eyebrow">A2A multi-agent client</div>', unsafe_allow_html=True)
st.markdown('<h1 class="hero">Choose an agent. Ask anything.</h1>', unsafe_allow_html=True)
st.markdown(
    '<p class="subtitle">The UI discovers each agent through its Agent Card and '
    "sends every request over the open Agent2Agent protocol.</p>",
    unsafe_allow_html=True,
)
st.markdown(
    f'<div class="agent-card"><h3>{safe_agent_name}</h3><p>{safe_description}</p></div>',
    unsafe_allow_html=True,
)

history = st.session_state.histories[selected_id]
if not history:
    skills = card.get("skills", [])
    examples = skills[0].get("examples", []) if skills else []
    if examples:
        st.caption("TRY AN AGENT-CARD EXAMPLE")
        columns = st.columns(min(2, len(examples)))
        for index, example in enumerate(examples[:4]):
            if columns[index % len(columns)].button(example, key=f"example-{selected_id}-{index}", width="stretch"):
                st.session_state.pending_question = example
                st.rerun()

for index, message in enumerate(history):
    with st.chat_message(message["role"]):
        if message["role"] == "user":
            st.markdown(message["content"])
        elif message.get("error"):
            st.error(message["error"])
        else:
            render_response(message["response"], f"{selected_id}-{index}")

typed_question = st.chat_input(
    f"Message {agent_name}…",
    disabled=not selected["online"],
)
question = typed_question or st.session_state.pop("pending_question", None)

if question:
    history.append({"role": "user", "content": question})
    with st.spinner(f"Waiting for {agent_name} over A2A…"):
        try:
            response = send_message_sync(selected["url"], question)
            history.append({"role": "assistant", "response": response})
        except Exception as error:
            history.append({"role": "assistant", "error": str(error)})
    st.rerun()
