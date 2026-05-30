"""Workflow executor.

The control flow is a small LangGraph state machine. The graph is overkill
for the happy path, but the *repair* edge is what makes it pay off: when a
step fails we don't unwind the run, we route into a repair subgraph that
proposes a patched step, retries it, and resumes.

Run versioning: each run is pinned to the workflow_version it started with.
A repair produces a new workflow row (version + 1) — parallel runs of the
same workflow are unaffected.
"""
from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
from uuid import UUID

from langgraph.graph import END, START, StateGraph
from pydantic import TypeAdapter
from sqlalchemy import desc, select

from . import repair_cache
from .browser import (
    browser_session,
    click_node,
    extract_text,
    fill_node,
    isolated_context,
    snapshot_a11y,
)
from .config import get_settings
from .db import RunEventRow, RunRow, WorkflowRow, session_scope
from .events import publish_event
from .llm import pick_element, propose_patch
from .schema_gen import Step

log = logging.getLogger("sbp.executor")

# Discriminated-union `Step` is an Annotated alias, not a class — use a
# TypeAdapter to validate inbound dicts (from repair-agent output or DB rows).
_STEP_ADAPTER: TypeAdapter[object] = TypeAdapter(Step)


@dataclass
class ExecState:
    run_id: UUID
    org_id: str
    workflow_id: UUID
    workflow_version: int
    steps: list[dict[str, Any]]
    cursor: int = 0
    results: list[dict[str, Any]] = field(default_factory=list)
    repairs_used: int = 0
    last_error: str | None = None
    finished: bool = False
    status: str = "running"
    # Browser handle is attached at run start, not part of LangGraph state.
    _page: Any = None
    _seq: int = 0


async def run_workflow(run_id: UUID) -> None:
    """Execute one run end-to-end. Called by the queue consumer."""
    state = await _load_state(run_id)
    if state is None:
        log.error("run %s not found or workflow missing", run_id)
        return

    settings = get_settings()
    await _mark_started(state)

    try:
        async with browser_session() as browser, isolated_context(browser) as ctx:
            page = await ctx.new_page()
            state._page = page
            graph = _build_graph()
            try:
                await asyncio.wait_for(
                    graph.ainvoke(state, config={"recursion_limit": 100}),
                    timeout=settings.run_timeout_s,
                )
            except asyncio.TimeoutError:
                state.status = "failed"
                state.last_error = f"run exceeded {settings.run_timeout_s}s timeout"
    except Exception as e:
        log.exception("run %s crashed", run_id)
        state.status = "failed"
        state.last_error = f"executor crash: {e}"

    await _persist_finished(state)


# --- Graph -----------------------------------------------------------------


def _build_graph():
    g = StateGraph(ExecState)
    g.add_node("step", _execute_step)
    g.add_node("repair", _repair_step)
    g.add_edge(START, "step")

    def after_step(s: ExecState) -> str:
        if s.finished:
            return END
        if s.last_error is not None:
            return "repair"
        return "step"

    def after_repair(s: ExecState) -> str:
        if s.finished:
            return END
        return "step"

    g.add_conditional_edges("step", after_step, {"step": "step", "repair": "repair", END: END})
    g.add_conditional_edges("repair", after_repair, {"step": "step", END: END})
    return g.compile()


# --- Nodes -----------------------------------------------------------------


async def _execute_step(state: ExecState) -> ExecState:
    if state.cursor >= len(state.steps):
        state.finished = True
        state.status = "succeeded"
        return state

    step = state.steps[state.cursor]
    await _emit(state, {"type": "step.started", "runId": str(state.run_id),
                        "stepIndex": state.cursor, "at": _now()})
    started = _now()
    try:
        output = await _dispatch(state, step)
        result = {
            "stepIndex": state.cursor,
            "status": "ok",
            "startedAt": started,
            "finishedAt": _now(),
            "output": output,
            "error": None,
        }
        state.results.append(result)
        await _emit(state, {"type": "step.finished", "runId": str(state.run_id),
                            "stepIndex": state.cursor, "result": result, "at": _now()})
        state.cursor += 1
        state.last_error = None
    except Exception as e:
        state.last_error = f"{type(e).__name__}: {e}"
        log.info("step %d failed: %s — entering repair", state.cursor, state.last_error)
    return state


async def _repair_step(state: ExecState) -> ExecState:
    settings = get_settings()
    if state.repairs_used >= settings.max_repairs_per_run:
        # Out of repair budget — fail the step and the run.
        await _record_failed_step(state, state.last_error or "unknown")
        state.finished = True
        state.status = "failed"
        return state

    state.repairs_used += 1
    failing_step = state.steps[state.cursor]
    nodes = await snapshot_a11y(state._page)
    await _emit(state, {"type": "repair.started", "runId": str(state.run_id),
                        "stepIndex": state.cursor,
                        "originalError": state.last_error or "", "at": _now()})

    # Cache hit?
    patch = await repair_cache.lookup(state.workflow_id, state.cursor, nodes)
    if patch is None:
        patch = await propose_patch(failing_step, state.last_error or "", nodes)
        if patch is not None:
            await repair_cache.store(state.workflow_id, state.cursor, nodes, patch)

    if patch is None:
        await _record_failed_step(state, state.last_error or "repair produced no patch")
        state.finished = True
        state.status = "failed"
        return state

    # Validate the patch against the schema before we trust it.
    try:
        _STEP_ADAPTER.validate_python(patch)
    except Exception as e:
        await _record_failed_step(state, f"invalid patch from repair: {e}")
        state.finished = True
        state.status = "failed"
        return state

    state.steps[state.cursor] = patch
    await _persist_patched_version(state, patch)
    await _emit(state, {"type": "repair.finished", "runId": str(state.run_id),
                        "stepIndex": state.cursor, "patch": patch, "at": _now()})
    state.last_error = None
    # Mark the step as repaired in the result list (it'll be replaced with `ok`
    # if the patched step succeeds on the next iteration).
    return state


# --- Action dispatch -------------------------------------------------------


async def _dispatch(state: ExecState, step: dict[str, Any]) -> Any:
    page = state._page
    kind = step["kind"]
    if kind == "navigate":
        wait = step.get("waitFor", "load")
        await page.goto(step["url"], wait_until=wait, timeout=15_000)
        return {"url": step["url"]}

    if kind == "wait":
        # Naive implementation — a real one would map condition → check.
        await page.wait_for_load_state("networkidle", timeout=step.get("timeoutMs", 10_000))
        return {"waited_for": step["condition"]}

    nodes = await snapshot_a11y(page)
    if not nodes:
        raise RuntimeError("no interactive elements found on page")

    if kind == "click":
        choice = await pick_element(step["intent"], step.get("role"), nodes)
        if choice.index < 0 or choice.confidence < 0.3:
            raise RuntimeError(f"could not resolve intent {step['intent']!r}")
        node = nodes[choice.index]
        await click_node(page, node)
        return {"clicked": node.name, "confidence": choice.confidence}

    if kind == "fill":
        choice = await pick_element(step["intent"], "textbox", nodes)
        if choice.index < 0 or choice.confidence < 0.3:
            raise RuntimeError(f"could not resolve field {step['intent']!r}")
        node = nodes[choice.index]
        value = _interpolate(step["value"], {})  # run input substitution
        await fill_node(page, node, value)
        return {"filled": node.name}

    if kind == "extract":
        choice = await pick_element(step["intent"], None, nodes)
        node = nodes[choice.index] if choice.index >= 0 else None
        text = await extract_text(page, node)
        return {"as": step.get("as") or step.get("as_"), "value": text}

    if kind == "assert":
        choice = await pick_element(step["intent"], None, nodes)
        if choice.index < 0 or choice.confidence < 0.3:
            raise AssertionError(f"assert failed: {step['intent']}")
        return {"asserted": step["intent"]}

    raise ValueError(f"unknown step kind: {kind}")


def _interpolate(value: str, run_input: dict[str, Any]) -> str:
    # Tiny {{var}} substitution — full templating belongs in a separate module.
    out = value
    for k, v in run_input.items():
        out = out.replace("{{" + k + "}}", str(v))
    return out


# --- Persistence -----------------------------------------------------------


async def _load_state(run_id: UUID) -> ExecState | None:
    async with session_scope() as s:
        run = await s.get(RunRow, run_id)
        if not run:
            return None
        wf = await s.execute(
            select(WorkflowRow).where(
                WorkflowRow.id == run.workflow_id,
                WorkflowRow.version == run.workflow_version,
            )
        )
        wf_row = wf.scalar_one_or_none()
        if not wf_row:
            return None
        return ExecState(
            run_id=run.id,
            org_id=run.org_id,
            workflow_id=wf_row.id,
            workflow_version=wf_row.version,
            steps=list(wf_row.steps),
        )


async def _mark_started(state: ExecState) -> None:
    async with session_scope() as s:
        run = await s.get(RunRow, state.run_id)
        if run:
            run.status = "running"
    await _emit(state, {"type": "run.started", "runId": str(state.run_id), "at": _now()})


async def _persist_finished(state: ExecState) -> None:
    finished_at = datetime.utcnow()
    async with session_scope() as s:
        run = await s.get(RunRow, state.run_id)
        if run:
            run.status = state.status
            run.results = state.results
            run.error = state.last_error if state.status == "failed" else None
            run.finished_at = finished_at
    await _emit(state, {"type": "run.finished", "runId": str(state.run_id),
                        "status": state.status, "at": _now()})


async def _record_failed_step(state: ExecState, error: str) -> None:
    result = {
        "stepIndex": state.cursor,
        "status": "failed",
        "startedAt": _now(),
        "finishedAt": _now(),
        "error": error,
    }
    state.results.append(result)
    await _emit(state, {"type": "step.finished", "runId": str(state.run_id),
                        "stepIndex": state.cursor, "result": result, "at": _now()})


async def _persist_patched_version(state: ExecState, patch: dict[str, Any]) -> None:
    """Create a new workflow version with the patched step replaced.

    Running executions are pinned to their starting version, so this never
    affects parallel runs.
    """
    async with session_scope() as s:
        latest = await s.execute(
            select(WorkflowRow)
            .where(WorkflowRow.id == state.workflow_id)
            .order_by(desc(WorkflowRow.version))
            .limit(1)
        )
        latest_row = latest.scalar_one()
        new_steps = list(latest_row.steps)
        new_steps[state.cursor] = patch
        new_row = WorkflowRow(
            id=latest_row.id,
            version=latest_row.version + 1,
            org_id=latest_row.org_id,
            name=latest_row.name,
            description=latest_row.description,
            steps=new_steps,
        )
        s.add(new_row)


async def _emit(state: ExecState, event: dict[str, Any]) -> None:
    state._seq += 1
    # Persist for replay, then publish for live subscribers. Order matters —
    # we don't want a late subscriber to miss an event because pubsub fired
    # before the DB write.
    async with session_scope() as s:
        s.add(RunEventRow(run_id=state.run_id, seq=state._seq, payload=event))
    await publish_event(state.run_id, event)


def _now() -> str:
    return datetime.utcnow().isoformat() + "Z"
