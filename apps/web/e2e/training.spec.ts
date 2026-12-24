import { expect, test } from '@playwright/test'

// Cần stack thật. E2E_CAMERA_FILE (tùy chọn) là file .mjpeg cho camera giả;
// E2E_CAMERA_REPS là số rep phải đếm được từ file đó.
test.skip(!process.env.E2E_BASE_URL, 'cần E2E_BASE_URL trỏ tới stack đang chạy')
const expectedReps = process.env.E2E_CAMERA_REPS

// Ứng dụng chỉ có một người dùng và test này xóa sạch dữ liệu ở cuối, nên phải cho phép rõ ràng.
test.skip(
  !process.env.E2E_ALLOW_DATA_RESET,
  'cần E2E_ALLOW_DATA_RESET=1 vì test xóa toàn bộ dữ liệu',
)

test('quay video, xem kết quả, lưu buổi tập, xem tiến độ, xóa dữ liệu', async ({ page }) => {
  test.setTimeout(120_000)
  await page.goto('/profile')
  await page.getByLabel('Tên hiển thị').fill('Người thử')
  await page.getByRole('button', { name: 'Lưu hồ sơ' }).click()
  await expect(page.getByText('Đã lưu hồ sơ.')).toBeVisible()
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Chào Người thử' })).toBeVisible()

  await page.getByRole('link', { name: 'Phân tích', exact: true }).click()
  await page.getByRole('button', { name: 'Mở camera' }).click()
  await page.getByRole('button', { name: 'Bắt đầu quay' }).click()
  await expect(page.getByText(/Đang quay/)).toBeVisible({ timeout: 10_000 })
  await page.waitForTimeout(expectedReps ? 16_000 : 3_000)
  await page.getByRole('button', { name: 'Dừng quay' }).click()
  await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: 'Phân tích' }).click()
  await expect(page.getByRole('heading', { name: 'Kết quả Squat' })).toBeVisible({
    timeout: 60_000,
  })

  if (expectedReps) {
    await expect(page.getByLabel('Số lần lặp')).toHaveValue(expectedReps)
    await page.getByRole('button', { name: 'Bắt đầu buổi tập và lưu' }).click()
    await page.getByRole('link', { name: 'buổi tập' }).click()
  } else {
    await expect(page.getByText('Không đủ dữ liệu để đánh giá')).toBeVisible()
    await page.getByRole('link', { name: 'Tổng quan' }).click()
    await page.getByRole('button', { name: 'Bắt đầu buổi tập' }).click()
  }

  await page.getByLabel('Bài tập').selectOption({ label: 'Chống đẩy' })
  await page.getByLabel('Số lần lặp').fill('12')
  await page.getByRole('button', { name: 'Thêm hiệp' }).click()
  await expect(page.getByRole('row', { name: /Chống đẩy/ })).toBeVisible()
  await page.getByRole('button', { name: 'Hoàn thành buổi tập' }).click()
  await expect(page.getByText(/Hoàn thành/).first()).toBeVisible()

  await page.getByRole('link', { name: 'Tiến độ' }).click()
  const total = 12 + Number(expectedReps ?? 0)
  await expect(page.getByRole('img', { name: new RegExp(`: ${total} lần`) })).toBeVisible()
  if (process.env.E2E_SCREENSHOTS) {
    const shot = (name: string) =>
      page.screenshot({ path: `${process.env.E2E_SCREENSHOTS}/${name}.png`, fullPage: true })
    await page.getByRole('img', { name: new RegExp(`: ${total} lần`) }).hover()
    await shot('progress')
    await page.getByRole('link', { name: 'Lịch sử' }).click()
    await page.getByRole('link', { name: /^Squat/ }).click()
    await expect(page.getByRole('heading', { name: 'Kết quả Squat' })).toBeVisible()
    await shot('analysis')
    await page.setViewportSize({ width: 390, height: 800 })
    await shot('analysis-narrow')
    await page.getByRole('link', { name: 'Tổng quan' }).click()
    await page.waitForTimeout(500)
    await shot('dashboard-narrow')
  }

  await page.getByRole('link', { name: 'Hồ sơ' }).click()
  await page.getByText('Xóa toàn bộ dữ liệu', { exact: true }).click()
  await page.getByRole('checkbox').check()
  await page.getByRole('button', { name: 'Xóa vĩnh viễn' }).click()
  await expect(page.getByText('Đã xóa toàn bộ dữ liệu.')).toBeVisible()
  await expect(page.getByLabel('Tên hiển thị')).toHaveValue('Bạn')
  await page.getByRole('link', { name: 'Lịch sử' }).click()
  await expect(page.getByText('Chưa có buổi tập nào.')).toBeVisible()
})
