import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

export default defineConfig({
  plugins: [react()],
  // Use the .env in the repo root. Only variables starting with VITE_ reach the browser.
  envDir: '..',
  // The API only accepts requests from this origin (CORS_ORIGINS), so never switch ports silently.
  server: { port: 5173, strictPort: true },
})
