import react from '@vitejs/plugin-react'
import { defineConfig } from 'vite'

// https://vite.dev/config/
export default defineConfig({
  plugins: [react()],
  server: {
    proxy: {
      // The browser only ever talks to /api/*; in dev this is forwarded to
      // the local FastAPI backend with the prefix stripped. In production,
      // VITE_API_BASE_URL (see lib/api.ts) should point directly at the
      // deployed API, or the hosting platform should reproduce this same
      // /api -> backend rewrite.
      '/api': {
        target: 'http://localhost:8020',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
