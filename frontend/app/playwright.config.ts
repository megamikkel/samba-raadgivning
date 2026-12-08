import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './e2e',
  timeout: 30_000,
  use: { baseURL: 'http://localhost:4183/', viewport: { width: 1440, height: 900 }, locale: 'da-DK' },
  webServer: { command: 'npm run preview', port: 4183, reuseExistingServer: true },
})
