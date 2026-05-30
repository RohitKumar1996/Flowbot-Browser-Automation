"""Thin LLM wrapper.

The worker has two LLM call sites:
  1. Resolve an intent ("the sign-in button") to an element in the accessibility tree
  2. Propose a repair patch when a step fails

Both are abstracted behind `pick_element` and `propose_patch` so the rest of
the executor doesn't care whether we're hitting Anthropic or the deterministic
mock used in dev/tests.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from .config import get_settings


@dataclass(frozen=True)
class AccessibilityNode:
    """A flattened accessibility-tree node — what the LLM sees."""

    index: int
    role: str
    name: str
    value: str = ""


@dataclass(frozen=True)
class ElementChoice:
    index: int
    confidence: float
    reasoning: str = ""


SYSTEM_PICK = """You select one UI element from an accessibility tree.

Given a user intent and a list of accessibility nodes, respond with JSON:
  {"index": <int>, "confidence": <float 0-1>, "reasoning": "<one sentence>"}

Pick the single best match. If nothing matches, set confidence to 0."""


SYSTEM_REPAIR = """You repair broken automation steps.

Given the original step (with intent), the error, and a snapshot of the live
accessibility tree, propose a corrected step. The corrected step must use the
same `kind` and `intent` field structure as the input — only the wording of
the intent or the action's parameters may change.

Respond with JSON matching the step schema."""


async def pick_element(
    intent: str,
    role_hint: str | None,
    nodes: list[AccessibilityNode],
) -> ElementChoice:
    """Pick the node that best matches `intent`."""
    settings = get_settings()
    if not settings.use_real_llm:
        return _mock_pick(intent, role_hint, nodes)

    from langchain_anthropic import ChatAnthropic
    from langchain_core.messages import HumanMessage, SystemMessage

    llm = ChatAnthropic(
        model="claude-haiku-4-5-20251001",
        api_key=settings.anthropic_api_key,
        max_tokens=200,
    )
    user = json.dumps(
        {
            "intent": intent,
            "role_hint": role_hint,
            "nodes": [{"i": n.index, "role": n.role, "name": n.name} for n in nodes],
        }
    )
    resp = await llm.ainvoke([SystemMessage(SYSTEM_PICK), HumanMessage(user)])
    try:
        parsed = json.loads(_extract_json(str(resp.content)))
        return ElementChoice(
            index=int(parsed["index"]),
            confidence=float(parsed.get("confidence", 0.5)),
            reasoning=str(parsed.get("reasoning", "")),
        )
    except (json.JSONDecodeError, KeyError, ValueError) as e:
        return ElementChoice(index=-1, confidence=0.0, reasoning=f"parse error: {e}")


async def propose_patch(
    original_step: dict[str, Any],
    error: str,
    nodes: list[AccessibilityNode],
) -> dict[str, Any] | None:
    """Propose a new step that should succeed where `original_step` failed."""
    settings = get_settings()
    if not settings.use_real_llm:
        return _mock_repair(original_step, error, nodes)

    from langchain_anthropic import ChatAnthropic
    from langchain_core.messages import HumanMessage, SystemMessage

    llm = ChatAnthropic(
        model="claude-sonnet-4-6",
        api_key=settings.anthropic_api_key,
        max_tokens=500,
    )
    user = json.dumps(
        {
            "original_step": original_step,
            "error": error,
            "nodes": [{"i": n.index, "role": n.role, "name": n.name} for n in nodes],
        }
    )
    resp = await llm.ainvoke([SystemMessage(SYSTEM_REPAIR), HumanMessage(user)])
    try:
        return json.loads(_extract_json(str(resp.content)))
    except json.JSONDecodeError:
        return None


def _extract_json(text: str) -> str:
    """Strip markdown fences if the model wrapped its JSON."""
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```", 2)[1]
        if text.startswith("json"):
            text = text[4:]
    return text.strip().strip("`").strip()


def _mock_pick(
    intent: str, role_hint: str | None, nodes: list[AccessibilityNode]
) -> ElementChoice:
    """Deterministic mock: first node whose name substring-matches the intent
    (case-insensitive), prefer matching role."""
    intent_low = intent.lower()
    intent_words = [w for w in intent_low.split() if len(w) > 2]
    best_idx = -1
    best_score = 0.0
    for n in nodes:
        name_low = n.name.lower()
        score = sum(1 for w in intent_words if w in name_low) / max(len(intent_words), 1)
        if role_hint and n.role == role_hint:
            score += 0.1
        if score > best_score:
            best_score = score
            best_idx = n.index
    if best_idx < 0:
        return ElementChoice(index=-1, confidence=0.0, reasoning="mock: no match")
    return ElementChoice(index=best_idx, confidence=min(best_score, 1.0), reasoning="mock match")


def _mock_repair(
    original_step: dict[str, Any], error: str, nodes: list[AccessibilityNode]
) -> dict[str, Any] | None:
    """Mock repair: keep the same step kind, broaden the intent by stripping
    determiners. Enough to demo the repair pipeline end-to-end without an LLM."""
    if "intent" not in original_step:
        return None
    intent: str = original_step["intent"]
    # Strip common qualifiers — a real LLM does something smarter.
    broadened = (
        intent.replace("the ", "")
        .replace("a ", "")
        .replace("button", "")
        .replace("link", "")
        .strip()
    )
    if broadened == intent or not broadened:
        return None
    patched = dict(original_step)
    patched["intent"] = broadened
    return patched
