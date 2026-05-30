"""Worker entrypoint — long-running BLPOP loop.

In production a pool of these runs behind a Kubernetes Deployment with
horizontal autoscaling keyed off Redis queue depth. Locally one is plenty.
"""
from __future__ import annotations

import asyncio
import json
import logging
from uuid import UUID

import redis.asyncio as redis

from .config import get_settings
from .executor import run_workflow

log = logging.getLogger("sbp.worker")

QUEUE_KEY = "runs:queue"


async def main() -> None:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())
    log.info("worker starting — queue=%s", QUEUE_KEY)
    client = redis.from_url(settings.redis_url, decode_responses=True)

    while True:
        item = await client.blpop(QUEUE_KEY, timeout=5)
        if item is None:
            continue
        _, payload = item
        try:
            data = json.loads(payload)
            run_id = UUID(data["run_id"])
        except (json.JSONDecodeError, KeyError, ValueError) as e:
            log.error("malformed queue payload: %s — %s", payload, e)
            continue
        log.info("dequeued run %s", run_id)
        try:
            await run_workflow(run_id)
        except Exception:
            log.exception("run_workflow raised — continuing loop")


if __name__ == "__main__":
    asyncio.run(main())
