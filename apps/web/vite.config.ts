import { createReadStream } from 'node:fs'
import { basename, join } from 'node:path'

import react from '@vitejs/plugin-react'
import { loadEnv, type Connect, type Plugin } from 'vite'
import { defineConfig } from 'vitest/config'

const MODELS_DIR = join(import.meta.dirname, '../../services/ai-python/data/models')

/** Phục vụ /models/* từ thư mục model của AI service, giống volume của nginx trong Docker. */
function poseModels(): Plugin {
  const serve: Connect.NextHandleFunction = (request, response) => {
    const file = basename(new URL(request.url ?? '/', 'http://localhost').pathname)
    createReadStream(join(MODELS_DIR, file))
      .on('error', () => {
        response.statusCode = 404
        response.end()
      })
      .pipe(response)
  }
  return {
    name: 'pose-models',
    configureServer: (server) => void server.middlewares.use('/models', serve),
    configurePreviewServer: (server) => void server.middlewares.use('/models', serve),
  }
}

// Như nginx: chặn MediaPipe gửi số liệu sử dụng về Google.
const headers = { 'Content-Security-Policy': "connect-src 'self'" }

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
    plugins: [react(), poseModels()],
    server: { port: Number(env.WEB_DEV_PORT || 15174), strictPort: true, proxy, headers },
    preview: { port: 15175, strictPort: true, headers },
    test: {
      environment: 'jsdom',
      include: ['src/**/*.test.{ts,tsx}'],
      setupFiles: './src/test/setup.ts',
    },
  }
})
