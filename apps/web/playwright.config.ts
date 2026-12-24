import { defineConfig, devices } from '@playwright/test'

// E2E_BASE_URL trỏ tới môi trường đang chạy (ví dụ Docker); nếu không có thì dùng bản build cục bộ.
const baseURL = process.env.E2E_BASE_URL

const cameraFile = process.env.E2E_CAMERA_FILE

export default defineConfig({
  testDir: './e2e',
  use: { baseURL: baseURL ?? 'http://localhost:15175' },
  projects: [
    {
      name: 'chromium',
      use: {
        ...devices['Desktop Chrome'],
        permissions: ['camera'],
        launchOptions: {
          args: [
            '--use-fake-ui-for-media-stream',
            '--use-fake-device-for-media-stream',
            ...(cameraFile ? [`--use-file-for-fake-video-capture=${cameraFile}`] : []),
          ],
        },
      },
    },
  ],
  webServer: baseURL ? undefined : { command: 'npm run preview', url: 'http://localhost:15175' },
})
