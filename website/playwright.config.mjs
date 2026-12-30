import { defineConfig } from '@playwright/test'
import { existsSync } from 'node:fs'

const channel = process.env.PW_CHANNEL || (existsSync('C:/Program Files/Google/Chrome/Application/chrome.exe') ? 'chrome' : undefined)
const baseURL = 'http://127.0.0.1:4817'

export default defineConfig({
  testDir: './e2e',
  workers: 3,
  reporter: 'list',
  use: { baseURL, channel, viewport: { width: 1366, height: 850 }, screenshot: 'only-on-failure' },
  webServer: {
    command: 'npm run preview -- --host 127.0.0.1 --port 4817 --strictPort',
    url: baseURL
  }
})
