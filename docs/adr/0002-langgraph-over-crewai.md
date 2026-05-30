# ADR 0002 — LangGraph over CrewAI for the executor

**Status**: accepted · **Date**: 2026-05-29

## Context

The executor needs to: (a) walk a deterministic list of steps, (b) on
failure, route to a repair subgraph, (c) resume the main flow with the
patched step. We evaluated LangGraph, CrewAI, and a hand-rolled state
machine.

## Decision

LangGraph.

**Why not CrewAI**: CrewAI models work as role-playing agents in dialogue.
That's a fit for "researcher writes a brief that an editor reviews"
patterns. Our problem is mechanical step execution with one exception path
— a state machine, not a conversation.

**Why not hand-rolled**: we'd build the same primitives (state, conditional
edges, recursion limit) ourselves, plus debugger and visualizer tooling.
LangGraph gives them free.

**Why LangGraph specifically**: the conditional-edge pattern fits the
"after_step" branching cleanly. State is a plain dataclass. The graph
compiles down to something we can reason about without holding a framework
in our head.

## Consequences

**Good**: small graph, clear control flow. LangSmith integration is one
import. State is testable without spinning up a browser.

**Bad**: we're now exposed to LangGraph's API evolution. Mitigation: keep
the surface area we use small (no checkpointing yet, no subgraphs beyond
repair, no streaming). If it breaks we can rewrite the 200-line graph
ourselves in a day.
