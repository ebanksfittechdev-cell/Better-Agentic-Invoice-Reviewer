import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  // Forward /api to Flask so the browser only ever talks to this origin: the session cookie is
  // sent on every request automatically and CORS doesn't come into play.
  server: { proxy: { '/api': 'http://127.0.0.1:5000' } },
})
