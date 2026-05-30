// Background service worker: routes step events from content scripts to storage.
import { defineBackground } from 'wxt/sandbox';
import { appendStep } from '../lib/storage';

export default defineBackground(() => {
  chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
    if (msg?.type === 'sbp.step' && msg.step) {
      appendStep(msg.step).then(() => sendResponse({ ok: true }));
      return true; // async response
    }
    return false;
  });
});
