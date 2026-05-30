import type { Config } from 'tailwindcss';

const config: Config = {
  content: ['./src/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        bg: '#0b0d12',
        surface: '#13161d',
        border: '#222731',
        muted: '#8a93a6',
        text: '#e6e9ef',
        accent: '#7c9cff',
        ok: '#4ade80',
        warn: '#fbbf24',
        err: '#f87171',
      },
    },
  },
  plugins: [],
};

export default config;
