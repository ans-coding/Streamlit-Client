# Chinook Explorer

A polished Streamlit chat interface for the neighboring
`Conversational-Database-Agent` project. Ask questions in plain English, review
the generated read-only SQL, explore tabular results, and download them as CSV.

## Run locally

The two repositories should sit beside one another:

```text
GitHub/
├── Conversational-Database-Agent/
└── Streamlit-Client/
    └── v1/
```

From this directory:

```bash
uv sync
uv run streamlit run app.py
```

Set `OPENAI_API_KEY` in your environment, or copy `.streamlit/secrets.toml.example`
to `.streamlit/secrets.toml` and add the key there.

The backend is installed as an editable local dependency, so changes to the
agent are reflected in the UI immediately.
