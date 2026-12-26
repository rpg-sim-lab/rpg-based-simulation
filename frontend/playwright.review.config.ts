// Local stills of the run review page (not CI): see review-capture/review.stills.ts
import { defineConfig } from '@playwright/test'

export default defineConfig({
  testDir: './review-capture',
  testMatch: '**/review.stills.ts',
  outputDir: './e2e-artifacts/review-run',
  timeout: 300_000,
  use: {
    baseURL: 'http://localhost:5178',
    viewport: { width: 1600, height: 1000 },
    launchOptions: process.env.PILOT_CHROMIUM ? { executablePath: process.env.PILOT_CHROMIUM } : {},
  },
  webServer: { command: 'npx vite --port 5178 --strictPort', url: 'http://localhost:5178/review.html', reuseExistingServer: false },
})
