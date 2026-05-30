# SBP Recorder Extension

WXT-based MV3 extension. Captures intent-based steps as the user clicks
through a workflow on any site.

## What gets recorded

| User action | Captured as |
|---|---|
| Page load / SPA route change | `navigate` |
| Click on any element | `click` with `intent` derived from ARIA label, text, or placeholder |
| Form field change | `fill` — `secret: true` for password fields, value templated as `{{slug}}` |

Nothing is stored as a CSS selector. The runtime resolves `intent` against
the live accessibility tree at execution time, which is what makes runs
survive site redesigns.

## Dev

```bash
pnpm --filter @sbp/extension dev   # hot-reload dev build
```

Then in Chrome: `chrome://extensions` → "Load unpacked" → `.output/chrome-mv3`.

## Build for store

```bash
pnpm --filter @sbp/extension build
# → .output/chrome-mv3 (Chrome Web Store)
```

## Limits

- Doesn't yet capture `extract`, `wait`, or `assert` steps — these need UI
  for the user to point-and-name (week-2 work)
- Iframe support pending
- Shadow-DOM elements are visible to the click listener but `deriveIntent`
  can't reach text outside the shadow root yet
