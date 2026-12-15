import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [react()],
  // Use the .env in the repo root. Only variables starting with VITE_ reach the browser.
  envDir: '..',
  // The API only accepts requests from this origin (CORS_ORIGINS), so never switch ports silently.
  server: { port: 5173, strictPort: true },
  test: {
    environment: 'jsdom',
    setupFiles: './src/test/setup.ts',
    testTimeout: 20_000,
    // West of UTC, where a date read as local time would show the day before.
    env: { TZ: 'America/New_York' },
  },
})
