"""Redis-backed queue and pub/sub.

The worker consumes from the `runs:queue` list (BLPOP) and publishes events
to `runs:events:{run_id}` while executing. The api subscribes per-run when a
client connects to the SSE endpoint.
"""
from __future__ import annotations

import json
from typing import Any
from uuid import UUID

import redis.asyncio as redis

from .config import get_settings

QUEUE_KEY = "runs:queue"


def events_channel(run_id: UUID) -> str:
    return f"runs:events:{run_id}"


_client: redis.Redis | None = None


def get_client() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(get_settings().redis_url, decode_responses=True)
    return _client


async def enqueue_run(run_id: UUID, org_id: str) -> None:
    payload = json.dumps({"run_id": str(run_id), "org_id": org_id})
    await get_client().rpush(QUEUE_KEY, payload)


async def publish_event(run_id: UUID, event: dict[str, Any]) -> None:
    await get_client().publish(events_channel(run_id), json.dumps(event))
