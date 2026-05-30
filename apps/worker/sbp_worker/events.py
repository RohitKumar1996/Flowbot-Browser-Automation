"""Pub/sub publisher — mirrors apps/api/sbp_api/queue.publish_event."""
from __future__ import annotations

import json
from typing import Any
from uuid import UUID

import redis.asyncio as redis

from .config import get_settings


def events_channel(run_id: UUID) -> str:
    return f"runs:events:{run_id}"


_client: redis.Redis | None = None


def get_client() -> redis.Redis:
    global _client
    if _client is None:
        _client = redis.from_url(get_settings().redis_url, decode_responses=True)
    return _client


async def publish_event(run_id: UUID, event: dict[str, Any]) -> None:
    await get_client().publish(events_channel(run_id), json.dumps(event))
