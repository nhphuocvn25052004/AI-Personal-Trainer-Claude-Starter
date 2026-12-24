import { expect, test } from '@playwright/test'

test('hiển thị trạng thái hệ thống', async ({ page }) => {
  // Có backend thật (E2E_BASE_URL) thì mọi dịch vụ phải sẵn sàng; không có thì phải báo lỗi rõ ràng.
  const expected = process.env.E2E_BASE_URL
    ? 'Tất cả dịch vụ đã sẵn sàng.'
    : 'Không kết nối được tới API.'

  await page.goto('/status')

  await expect(page.getByRole('heading', { name: 'AI Personal Trainer' })).toBeVisible()
  await expect(page.getByText(expected)).toBeVisible()
})
