import { defineConfig } from 'wxt';

export default defineConfig({
  srcDir: 'src',
  modules: ['@wxt-dev/module-react'],
  manifest: {
    name: 'Semantic Browser Platform — Recorder',
    description: 'Record browser workflows for the SBP runtime.',
    permissions: ['activeTab', 'storage', 'scripting'],
    host_permissions: ['<all_urls>'],
    action: { default_title: 'SBP Recorder' },
  },
});
