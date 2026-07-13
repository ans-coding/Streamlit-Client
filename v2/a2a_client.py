"""Small, UI-friendly client for discovering and calling A2A agents."""

from __future__ import annotations

import asyncio
import json
import tomllib
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

import httpx
from a2a.client import ClientConfig, create_client
from a2a.helpers import get_message_text, get_stream_response_text, new_text_message
from a2a.types.a2a_pb2 import Role, SendMessageRequest


@dataclass(frozen=True)
class AgentEndpoint:
    id: str
    name: str
    url: str
    description: str = ""


def load_registry(path: Path | None = None) -> list[AgentEndpoint]:
    registry_path = path or Path(__file__).with_name("agents.toml")
    with registry_path.open("rb") as registry_file:
        data = tomllib.load(registry_file)

    return [AgentEndpoint(**agent) for agent in data.get("agents", [])]


async def discover_agent(endpoint: AgentEndpoint) -> dict[str, Any]:
    """Read an agent's public Agent Card from its well-known URL."""
    card_url = f"{endpoint.url.rstrip('/')}/.well-known/agent-card.json"
    try:
        async with httpx.AsyncClient(timeout=2.5) as client:
            response = await client.get(card_url)
            response.raise_for_status()
            card = response.json()
        return {
            **asdict(endpoint),
            "online": True,
            "card": card,
            "error": None,
        }
    except Exception as error:
        return {
            **asdict(endpoint),
            "online": False,
            "card": None,
            "error": str(error),
        }


async def discover_agents(endpoints: list[AgentEndpoint]) -> list[dict[str, Any]]:
    return list(await asyncio.gather(*(discover_agent(endpoint) for endpoint in endpoints)))


def discover_agents_sync(endpoints: list[AgentEndpoint]) -> list[dict[str, Any]]:
    return asyncio.run(discover_agents(endpoints))


def _extract_text(event: Any) -> str:
    """Extract text from either a direct A2A Message or a completed Task."""
    if hasattr(event, "HasField"):
        try:
            text = get_stream_response_text(event)
            if text:
                return text
        except (TypeError, ValueError):
            pass

    if getattr(event, "parts", None):
        return get_message_text(event)

    status = getattr(event, "status", None)
    status_message = getattr(status, "message", None)
    if status_message and getattr(status_message, "parts", None):
        return get_message_text(status_message)

    artifacts = getattr(event, "artifacts", None) or []
    for artifact in reversed(artifacts):
        parts = getattr(artifact, "parts", None)
        if parts:
            texts = [getattr(part, "text", "") for part in parts]
            text = "\n".join(value for value in texts if value)
            if text:
                return text
    return ""


async def send_message(agent_url: str, question: str) -> dict[str, Any]:
    """Send one non-streaming A2A message and normalize the response for the UI."""
    config = ClientConfig(streaming=False)
    client = await create_client(agent=agent_url, client_config=config)
    request = SendMessageRequest(
        message=new_text_message(question, role=Role.ROLE_USER)
    )

    response_text = ""
    try:
        async for event in client.send_message(request):
            extracted = _extract_text(event)
            if extracted:
                response_text = extracted
    finally:
        await client.close()

    if not response_text:
        raise RuntimeError("The agent completed without returning a text response.")

    try:
        payload = json.loads(response_text)
    except json.JSONDecodeError:
        payload = {"answer": response_text}

    return {
        "payload": payload,
        "raw_text": response_text,
        "protocol": "A2A 1.0 / JSON-RPC",
        "agent_url": agent_url,
    }


def send_message_sync(agent_url: str, question: str) -> dict[str, Any]:
    return asyncio.run(send_message(agent_url, question))
