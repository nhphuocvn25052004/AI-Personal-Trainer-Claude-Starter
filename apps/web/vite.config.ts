import react from '@vitejs/plugin-react'
import { loadEnv } from 'vite'
import { defineConfig } from 'vitest/config'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, import.meta.dirname, '')
  // Cùng quy ước với nginx trong Docker: /api/* được chuyển tới Go API, bỏ tiền tố /api.
  const proxy = {
    '/api': {
      target: env.API_PROXY_TARGET || 'http://localhost:18080',
      rewrite: (path: string) => path.replace(/^\/api/, ''),
    },
  }
  return {
    plugins: [react()],
    server: { port: Number(env.WEB_DEV_PORT || 15174), strictPort: true, proxy },
    preview: { port: 15175, strictPort: true },
    test: {
      environment: 'jsdom',
      include: ['src/**/*.test.{ts,tsx}'],
      setupFiles: './src/test/setup.ts',
    },
  }
})
