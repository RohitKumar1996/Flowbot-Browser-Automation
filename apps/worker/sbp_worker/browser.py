"""Playwright wrapper.

One BrowserContext per run — never reused across orgs. The accessibility tree
snapshot is the *only* thing the LLM sees, never raw HTML, which keeps prompts
small and avoids leaking page content into traces unnecessarily.
"""
from __future__ import annotations

from contextlib import asynccontextmanager
from typing import Any

from playwright.async_api import Browser, BrowserContext, Page, async_playwright

from .config import get_settings
from .llm import AccessibilityNode

# Roles we surface to the LLM. Filtering keeps the prompt under control on
# heavy pages and matches the actions our schema can perform.
_INTERACTIVE_ROLES = {
    "button",
    "link",
    "textbox",
    "checkbox",
    "radio",
    "combobox",
    "tab",
    "menuitem",
    "heading",
    "img",
}


@asynccontextmanager
async def browser_session():
    settings = get_settings()
    async with async_playwright() as pw:
        browser: Browser = await pw.chromium.launch(headless=settings.playwright_headless)
        try:
            yield browser
        finally:
            await browser.close()


@asynccontextmanager
async def isolated_context(browser: Browser):
    """Fresh context per run — guarantees no cookie/storage leak across orgs."""
    ctx: BrowserContext = await browser.new_context()
    try:
        yield ctx
    finally:
        await ctx.close()


async def snapshot_a11y(page: Page, limit: int = 80) -> list[AccessibilityNode]:
    """Flatten the accessibility tree to a list of interactive nodes.

    Limited to `limit` entries to keep LLM prompt cost predictable.
    """
    tree = await page.accessibility.snapshot(interesting_only=True)
    if not tree:
        return []
    out: list[AccessibilityNode] = []

    def walk(node: dict[str, Any]) -> None:
        if len(out) >= limit:
            return
        role = str(node.get("role", ""))
        name = str(node.get("name", "")).strip()
        if role in _INTERACTIVE_ROLES and name:
            out.append(
                AccessibilityNode(
                    index=len(out),
                    role=role,
                    name=name[:200],
                    value=str(node.get("value", ""))[:200],
                )
            )
        for child in node.get("children", []) or []:
            walk(child)

    walk(tree)
    return out


async def click_node(page: Page, node: AccessibilityNode) -> None:
    locator = page.get_by_role(node.role, name=node.name, exact=False).first  # type: ignore[arg-type]
    await locator.click(timeout=5_000)


async def fill_node(page: Page, node: AccessibilityNode, value: str) -> None:
    locator = page.get_by_role(node.role, name=node.name, exact=False).first  # type: ignore[arg-type]
    await locator.fill(value, timeout=5_000)


async def extract_text(page: Page, node: AccessibilityNode | None) -> str:
    if node is None:
        return await page.title()
    locator = page.get_by_role(node.role, name=node.name, exact=False).first  # type: ignore[arg-type]
    return (await locator.text_content(timeout=5_000)) or ""
