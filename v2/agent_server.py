"""Expose the conversational database package as an A2A 1.0 agent."""

from __future__ import annotations

import asyncio
import json
import os
from collections.abc import Callable
from typing import Any

import uvicorn
from a2a.helpers import new_text_message
from a2a.server.agent_execution import AgentExecutor, RequestContext
from a2a.server.events import EventQueue
from a2a.server.request_handlers import DefaultRequestHandler
from a2a.server.routes import create_agent_card_routes, create_jsonrpc_routes
from a2a.server.tasks import InMemoryTaskStore
from a2a.types import AgentCapabilities, AgentCard, AgentInterface, AgentSkill
from starlette.applications import Starlette

from conversational_database_agent import ask_database


class DatabaseAgentExecutor(AgentExecutor):
    """Bridge A2A messages to the existing synchronous database service."""

    def __init__(self, invoke: Callable[[str], dict[str, Any]] = ask_database):
        self.invoke = invoke

    async def execute(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        question = context.get_user_input()
        try:
            result = await asyncio.to_thread(self.invoke, question)
            response = json.dumps(result, default=str)
        except Exception as error:
            response = json.dumps({"error": str(error)})

        await event_queue.enqueue_event(new_text_message(response))

    async def cancel(
        self,
        context: RequestContext,
        event_queue: EventQueue,
    ) -> None:
        raise RuntimeError("This agent completes requests synchronously and cannot cancel them.")


def create_agent_card(public_url: str) -> AgentCard:
    skill = AgentSkill(
        id="query_chinook",
        name="Query the Chinook music database",
        description=(
            "Translates natural-language questions into safe read-only SQL and "
            "returns structured rows, the generated SQL, and a short explanation."
        ),
        tags=["database", "sql", "music", "chinook", "analytics"],
        examples=[
            "Who are the 10 artists with the most albums?",
            "Which countries have generated the most revenue?",
            "What are the five best-selling genres?",
        ],
    )
    return AgentCard(
        name="Chinook Database Agent",
        description="A read-only conversational analyst for the Chinook music store.",
        version="2.0.0",
        default_input_modes=["text/plain"],
        default_output_modes=["text/plain"],
        capabilities=AgentCapabilities(streaming=False),
        supported_interfaces=[
            AgentInterface(protocol_binding="JSONRPC", url=public_url)
        ],
        skills=[skill],
    )


def create_app(
    executor: AgentExecutor | None = None,
    public_url: str | None = None,
) -> Starlette:
    public_url = public_url or os.getenv("A2A_AGENT_URL", "http://127.0.0.1:9999")
    agent_card = create_agent_card(public_url)
    request_handler = DefaultRequestHandler(
        agent_executor=executor or DatabaseAgentExecutor(),
        task_store=InMemoryTaskStore(),
        agent_card=agent_card,
    )
    routes = [
        *create_agent_card_routes(agent_card),
        *create_jsonrpc_routes(request_handler, "/"),
    ]
    return Starlette(routes=routes)


app = create_app()


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=9999)
