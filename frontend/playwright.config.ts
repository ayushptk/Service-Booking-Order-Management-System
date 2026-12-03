import { defineConfig } from '@playwright/test';
export default defineConfig({ testDir: './e2e', workers: 1, timeout: 90000, use: { baseURL: 'http://localhost:3000', channel: 'chrome', viewport: { width: 1440, height: 1000 } } });
