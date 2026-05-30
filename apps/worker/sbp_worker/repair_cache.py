"""Repair-patch cache backed by Qdrant.

Key idea: the same broken page heals from cache on the next run. We key
patches by `(workflow_id, step_index, dom_hash)` where `dom_hash` is a hash
of the accessibility-tree snapshot, so structurally similar pages share a hit.

This is the lever that keeps $/run from exploding as a target site stays
broken — only the first run pays the LLM cost.
"""
from __future__ import annotations

import hashlib
import json
import logging
from typing import Any
from uuid import UUID

from qdrant_client import AsyncQdrantClient
from qdrant_client.http import models as qm

from .config import get_settings
from .llm import AccessibilityNode

log = logging.getLogger("sbp.repair_cache")

_client: AsyncQdrantClient | None = None
_initialized = False


def dom_hash(nodes: list[AccessibilityNode]) -> str:
    """Stable hash over (role, name) of interactive nodes. Order matters."""
    h = hashlib.sha256()
    for n in nodes:
        h.update(f"{n.role}|{n.name}\n".encode())
    return h.hexdigest()


def _key(workflow_id: UUID, step_index: int, dom_h: str) -> int:
    """Qdrant accepts int or uuid IDs — we derive a stable int from the tuple."""
    raw = f"{workflow_id}:{step_index}:{dom_h}".encode()
    return int.from_bytes(hashlib.sha256(raw).digest()[:8], "big")


async def _ensure_collection() -> AsyncQdrantClient:
    global _client, _initialized
    settings = get_settings()
    if _client is None:
        _client = AsyncQdrantClient(url=settings.qdrant_url)
    if not _initialized:
        try:
            await _client.get_collection(settings.qdrant_collection)
        except Exception:
            # Dummy 1-d vector — we only use the cache for exact key lookup,
            # not similarity search. Vector search comes later for "this DOM
            # is similar to one we've seen" routing.
            await _client.create_collection(
                collection_name=settings.qdrant_collection,
                vectors_config=qm.VectorParams(size=1, distance=qm.Distance.COSINE),
            )
        _initialized = True
    return _client


async def lookup(
    workflow_id: UUID, step_index: int, nodes: list[AccessibilityNode]
) -> dict[str, Any] | None:
    try:
        client = await _ensure_collection()
        settings = get_settings()
        point_id = _key(workflow_id, step_index, dom_hash(nodes))
        result = await client.retrieve(
            collection_name=settings.qdrant_collection,
            ids=[point_id],
            with_payload=True,
        )
        if not result:
            return None
        return result[0].payload.get("patch") if result[0].payload else None
    except Exception as e:
        # Cache is best-effort — never fail the run because of it.
        log.warning("repair cache lookup failed: %s", e)
        return None


async def store(
    workflow_id: UUID,
    step_index: int,
    nodes: list[AccessibilityNode],
    patch: dict[str, Any],
) -> None:
    try:
        client = await _ensure_collection()
        settings = get_settings()
        point_id = _key(workflow_id, step_index, dom_hash(nodes))
        await client.upsert(
            collection_name=settings.qdrant_collection,
            points=[
                qm.PointStruct(
                    id=point_id,
                    vector=[0.0],
                    payload={
                        "workflow_id": str(workflow_id),
                        "step_index": step_index,
                        "patch": patch,
                    },
                )
            ],
        )
    except Exception as e:
        log.warning("repair cache store failed: %s", e)
