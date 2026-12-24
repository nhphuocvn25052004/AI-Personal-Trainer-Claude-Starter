/// <reference lib="dom" />
import { expect, test } from '@playwright/test'

// Cần stack thật có model. Không gửi video nên không đụng tới dữ liệu.
// E2E_CAMERA_FILE là file .mjpeg hoặc .y4m có người đứng trọn khung hình.
test.skip(!process.env.E2E_BASE_URL, 'cần E2E_BASE_URL trỏ tới stack đang chạy')

test('mở camera thì nhận diện ngay trong trình duyệt, không gửi gì ra ngoài', async ({
  page,
  baseURL,
}) => {
  const origin = new URL(baseURL!).origin
  const outside: string[] = []
  page.on('response', (response) => {
    const url = response.url()
    if (/^https?:/.test(url) && new URL(url).origin !== origin) outside.push(url)
  })
  await page.addInitScript(() => {
    const blocked: string[] = []
    Object.assign(window, { blocked })
    document.addEventListener('securitypolicyviolation', (e) => blocked.push(e.blockedURI))
  })

  await page.goto('/train')
  await page.getByRole('button', { name: 'Mở camera' }).click()
  const expected = process.env.E2E_CAMERA_FILE ? 'Đã thấy người.' : /Chưa thấy người/
  await expect(page.getByText(expected)).toBeVisible({ timeout: 30_000 })

  if (process.env.E2E_CAMERA_FILE) {
    const drawn = () =>
      page.locator('.camera canvas').evaluateAll((canvases) =>
        (canvases as HTMLCanvasElement[]).map((canvas) => {
          const { width, height } = canvas
          const pixels = canvas.getContext('2d')!.getImageData(0, 0, width, height).data
          return pixels.some((value) => value > 0)
        }),
      )
    await expect.poll(drawn).toEqual([true, true])
  }
  if (process.env.E2E_SCREENSHOTS) {
    await page.screenshot({ path: `${process.env.E2E_SCREENSHOTS}/pose.png` })
  }

  // MediaPipe gửi số liệu sử dụng khi đóng; CSP phải chặn lại.
  await page.getByRole('button', { name: 'Tắt camera' }).click()
  await page.waitForTimeout(1_000)
  expect(outside).toEqual([])
  const blocked = await page.evaluate(() => (window as unknown as { blocked: string[] }).blocked)
  // "eval" là phép thử của zod khi trang tải; zod tự bắt lỗi và chạy tiếp.
  const known = (url: string) => url === 'eval' || url.startsWith('https://odml.pa.googleapis.com/')
  expect(blocked.filter((url) => !known(url))).toEqual([])
})
