/**
 * Derive a plain-English "intent" for an element from its accessible name,
 * role, and nearby text. The exec runtime uses LLM-based intent resolution,
 * so we don't need a CSS selector — a short, distinctive label is enough.
 */
export function deriveIntent(el: Element): string {
  const aria = (el.getAttribute('aria-label') || '').trim();
  if (aria) return aria;

  const labelledBy = el.getAttribute('aria-labelledby');
  if (labelledBy) {
    const ref = document.getElementById(labelledBy);
    if (ref?.textContent) return ref.textContent.trim().slice(0, 80);
  }

  const text = (el.textContent || '').trim().replace(/\s+/g, ' ');
  if (text && text.length <= 80) return text;

  const name = el.getAttribute('name');
  if (name) return name;

  const placeholder = el.getAttribute('placeholder');
  if (placeholder) return placeholder;

  // Last resort: associated label
  if (el instanceof HTMLInputElement && el.id) {
    const label = document.querySelector(`label[for="${el.id}"]`);
    if (label?.textContent) return label.textContent.trim();
  }

  return el.tagName.toLowerCase();
}

export function deriveRole(el: Element): string | undefined {
  const explicit = el.getAttribute('role');
  if (explicit) return explicit;
  const tag = el.tagName.toLowerCase();
  if (tag === 'button') return 'button';
  if (tag === 'a') return 'link';
  if (tag === 'input') {
    const type = (el as HTMLInputElement).type;
    if (type === 'checkbox') return 'checkbox';
    if (type === 'radio') return 'radio';
    return 'textbox';
  }
  if (tag === 'textarea') return 'textbox';
  if (tag === 'select') return 'combobox';
  return undefined;
}
