# Version 2 — A2A Agent Workspace

Version 2 replaces the direct Python call with a genuine Agent2Agent boundary.
The Streamlit process is an A2A client; the conversational database runs as an
independent A2A server.

## Architecture

```text
Streamlit UI
  └─ discovers /.well-known/agent-card.json
  └─ sends A2A message/send over JSON-RPC
          ↓
Chinook Database A2A Agent
  └─ invokes conversational_database_agent.ask_database()
  └─ returns structured JSON in an A2A Message
```

## Run it

Open two terminals in this directory.

Terminal 1 — start the database agent:

```bash
uv sync
uv run python agent_server.py
```

Terminal 2 — start the UI:

```bash
uv run streamlit run app.py
```

Open <http://localhost:8501>. The database agent is advertised at
<http://127.0.0.1:9999/.well-known/agent-card.json>.

The agent server reads `OPENAI_API_KEY` through the neighboring database
package's existing `.env` support. The Streamlit UI does not receive the key.

## Add another agent

Append an entry to `agents.toml`:

```toml
[[agents]]
id = "my-agent"
name = "My Agent"
url = "http://127.0.0.1:10000"
description = "What the agent does."
```

As long as that URL exposes an A2A 1.0 Agent Card and compatible JSON-RPC
interface, it will become another option in the sidebar.
