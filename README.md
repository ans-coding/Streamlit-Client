# Streamlit Agent Clients

Two versions of the Chinook conversational database UI are preserved here.

| Version | Architecture | Use it when |
| --- | --- | --- |
| [`v1/`](v1/) | Streamlit imports the database package directly | You want the simplest local setup |
| [`v2/`](v2/) | Streamlit discovers and calls independent agents over A2A | You want agent selection and a real service boundary |

Each version has its own setup and run instructions. Version 1 is preserved as
the original implementation; new A2A development belongs in version 2.
