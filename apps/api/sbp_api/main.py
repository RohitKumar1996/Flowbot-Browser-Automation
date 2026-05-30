from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from datetime import datetime
from uuid import UUID, uuid4

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy import desc, select

from .auth import Principal, require_principal
from .config import Settings, get_settings
from .db import RunEventRow, RunRow, WorkflowRow, get_engine, session_scope
from .queue import enqueue_run, events_channel, get_client
from .schema_gen import Run, RunEvent, Workflow, WorkflowInput

log = logging.getLogger("sbp.api")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    # Eagerly init the engine so connection errors surface at boot, not first request.
    get_engine()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    logging.basicConfig(level=settings.log_level.upper())

    app = FastAPI(
        title="Semantic Browser Platform API",
        version="0.1.0",
        lifespan=lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # --- Health -------------------------------------------------------------

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/ready")
    async def ready() -> dict[str, str]:
        # Verify both Postgres and Redis are reachable.
        async with session_scope() as s:
            await s.execute(select(1))
        await get_client().ping()
        return {"status": "ready"}

    # --- Workflows ----------------------------------------------------------

    @app.post("/workflows", response_model=Workflow, status_code=status.HTTP_201_CREATED)
    async def create_workflow(
        body: WorkflowInput,
        principal: Principal = Depends(require_principal),
    ) -> Workflow:
        wf_id = uuid4()
        async with session_scope() as s:
            row = WorkflowRow(
                id=wf_id,
                version=0,
                org_id=principal.org_id,
                name=body.name,
                description=body.description,
                steps=[step.model_dump(by_alias=True) for step in body.steps],
            )
            s.add(row)
            await s.flush()
            return _row_to_workflow(row)

    @app.get("/workflows", response_model=list[Workflow])
    async def list_workflows(
        principal: Principal = Depends(require_principal),
    ) -> list[Workflow]:
        async with session_scope() as s:
            # Only the latest version of each workflow.
            sub = (
                select(WorkflowRow.id, WorkflowRow.version)
                .where(WorkflowRow.org_id == principal.org_id)
                .order_by(WorkflowRow.id, desc(WorkflowRow.version))
                .distinct(WorkflowRow.id)
                .subquery()
            )
            result = await s.execute(
                select(WorkflowRow).join(
                    sub,
                    (WorkflowRow.id == sub.c.id) & (WorkflowRow.version == sub.c.version),
                )
            )
            return [_row_to_workflow(r) for r in result.scalars()]

    @app.get("/workflows/{workflow_id}", response_model=Workflow)
    async def get_workflow(
        workflow_id: UUID,
        version: int | None = None,
        principal: Principal = Depends(require_principal),
    ) -> Workflow:
        async with session_scope() as s:
            row = await _load_workflow(s, principal.org_id, workflow_id, version)
            return _row_to_workflow(row)

    @app.get("/workflows/{workflow_id}/versions", response_model=list[Workflow])
    async def list_versions(
        workflow_id: UUID,
        principal: Principal = Depends(require_principal),
    ) -> list[Workflow]:
        async with session_scope() as s:
            result = await s.execute(
                select(WorkflowRow)
                .where(
                    WorkflowRow.id == workflow_id,
                    WorkflowRow.org_id == principal.org_id,
                )
                .order_by(WorkflowRow.version)
            )
            rows = list(result.scalars())
            if not rows:
                raise HTTPException(404, "workflow not found")
            return [_row_to_workflow(r) for r in rows]

    # --- Runs ---------------------------------------------------------------

    @app.post("/workflows/{workflow_id}/runs", response_model=Run, status_code=201)
    async def trigger_run(
        workflow_id: UUID,
        input_payload: dict[str, object] | None = None,
        principal: Principal = Depends(require_principal),
    ) -> Run:
        async with session_scope() as s:
            wf = await _load_workflow(s, principal.org_id, workflow_id, version=None)
            run = RunRow(
                org_id=principal.org_id,
                workflow_id=wf.id,
                workflow_version=wf.version,
                status="pending",
                input=input_payload or {},
            )
            s.add(run)
            await s.flush()
            await enqueue_run(run.id, principal.org_id)
            return _row_to_run(run)

    @app.get("/runs", response_model=list[Run])
    async def list_runs(
        workflow_id: UUID | None = None,
        principal: Principal = Depends(require_principal),
    ) -> list[Run]:
        async with session_scope() as s:
            stmt = (
                select(RunRow)
                .where(RunRow.org_id == principal.org_id)
                .order_by(desc(RunRow.started_at))
                .limit(100)
            )
            if workflow_id is not None:
                stmt = stmt.where(RunRow.workflow_id == workflow_id)
            result = await s.execute(stmt)
            return [_row_to_run(r) for r in result.scalars()]

    @app.get("/runs/{run_id}", response_model=Run)
    async def get_run(
        run_id: UUID,
        principal: Principal = Depends(require_principal),
    ) -> Run:
        async with session_scope() as s:
            row = await s.get(RunRow, run_id)
            if not row or row.org_id != principal.org_id:
                raise HTTPException(404, "run not found")
            return _row_to_run(row)

    @app.get("/runs/{run_id}/events")
    async def run_events(
        run_id: UUID,
        principal: Principal = Depends(require_principal),
    ) -> StreamingResponse:
        # Verify the run belongs to the caller before we open a subscription.
        async with session_scope() as s:
            row = await s.get(RunRow, run_id)
            if not row or row.org_id != principal.org_id:
                raise HTTPException(404, "run not found")
            terminal = row.status in ("succeeded", "failed", "cancelled")

        async def event_stream() -> AsyncIterator[bytes]:
            # First, replay any historical events.
            async with session_scope() as s:
                result = await s.execute(
                    select(RunEventRow)
                    .where(RunEventRow.run_id == run_id)
                    .order_by(RunEventRow.seq)
                )
                for ev in result.scalars():
                    yield f"data: {json.dumps(ev.payload)}\n\n".encode()
            if terminal:
                return
            # Then subscribe for live events.
            pubsub = get_client().pubsub()
            await pubsub.subscribe(events_channel(run_id))
            try:
                async for message in pubsub.listen():
                    if message["type"] != "message":
                        continue
                    yield f"data: {message['data']}\n\n".encode()
                    payload = json.loads(message["data"])
                    if payload.get("type") == "run.finished":
                        break
            finally:
                await pubsub.unsubscribe(events_channel(run_id))
                await pubsub.close()

        return StreamingResponse(event_stream(), media_type="text/event-stream")

    return app


# --- Helpers ----------------------------------------------------------------


async def _load_workflow(
    session,
    org_id: str,
    workflow_id: UUID,
    version: int | None,
) -> WorkflowRow:
    stmt = select(WorkflowRow).where(
        WorkflowRow.id == workflow_id,
        WorkflowRow.org_id == org_id,
    )
    if version is not None:
        stmt = stmt.where(WorkflowRow.version == version)
    else:
        stmt = stmt.order_by(desc(WorkflowRow.version)).limit(1)
    result = await session.execute(stmt)
    row = result.scalar_one_or_none()
    if not row:
        raise HTTPException(404, "workflow not found")
    return row


def _row_to_workflow(row: WorkflowRow) -> Workflow:
    return Workflow.model_validate(
        {
            "id": row.id,
            "orgId": row.org_id,
            "version": row.version,
            "name": row.name,
            "description": row.description,
            "steps": row.steps,
            "createdAt": row.created_at,
            "updatedAt": row.updated_at,
        }
    )


def _row_to_run(row: RunRow) -> Run:
    return Run.model_validate(
        {
            "id": row.id,
            "orgId": row.org_id,
            "workflowId": row.workflow_id,
            "workflowVersion": row.workflow_version,
            "status": row.status,
            "input": row.input,
            "results": row.results,
            "startedAt": row.started_at,
            "finishedAt": row.finished_at,
            "error": row.error,
        }
    )


app = create_app()
