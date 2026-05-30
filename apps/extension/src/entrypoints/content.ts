// Content script: captures user interactions and forwards them to the
// background, which appends to storage. Capture-phase listeners so we see
// the click before site handlers prevent default / re-route.
import { defineContentScript } from 'wxt/sandbox';
import { deriveIntent, deriveRole } from '../lib/intent';

export default defineContentScript({
  matches: ['<all_urls>'],
  runAt: 'document_start',
  main() {
    let lastUrl = location.href;

    function send(step: unknown) {
      chrome.runtime.sendMessage({ type: 'sbp.step', step }).catch(() => {
        // Recorder not active or context invalidated — ignore.
      });
    }

    // Initial navigation is sent on injection
    send({ kind: 'navigate', url: location.href, waitFor: 'load' });

    // SPA route changes
    const obs = new MutationObserver(() => {
      if (location.href !== lastUrl) {
        lastUrl = location.href;
        send({ kind: 'navigate', url: location.href, waitFor: 'domcontentloaded' });
      }
    });
    obs.observe(document, { subtree: true, childList: true });

    document.addEventListener(
      'click',
      (e) => {
        const target = e.target as Element | null;
        if (!target) return;
        const intent = deriveIntent(target);
        if (!intent) return;
        const role = deriveRole(target);
        send({ kind: 'click', intent, ...(role ? { role } : {}) });
      },
      true,
    );

    document.addEventListener(
      'change',
      (e) => {
        const target = e.target as HTMLInputElement | HTMLTextAreaElement | null;
        if (!target) return;
        if (!(target instanceof HTMLInputElement) && !(target instanceof HTMLTextAreaElement)) {
          return;
        }
        const intent = deriveIntent(target);
        const isSecret =
          target instanceof HTMLInputElement && target.type === 'password';
        send({
          kind: 'fill',
          intent,
          value: isSecret ? `{{${slug(intent)}}}` : target.value,
          secret: isSecret,
        });
      },
      true,
    );
  },
});

function slug(s: string): string {
  return s
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '_')
    .replace(/^_+|_+$/g, '')
    .slice(0, 24);
}
