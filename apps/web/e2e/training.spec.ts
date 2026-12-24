import { expect, test } from '@playwright/test'

// Cần stack thật. E2E_CAMERA_FILE (tùy chọn) là file .mjpeg cho camera giả;
// E2E_CAMERA_REPS là số rep phải đếm được từ file đó.
test.skip(!process.env.E2E_BASE_URL, 'cần E2E_BASE_URL trỏ tới stack đang chạy')
const expectedReps = process.env.E2E_CAMERA_REPS

test('đăng ký, quay video, xem kết quả, lưu buổi tập, xem tiến độ, xóa tài khoản', async ({
  page,
}) => {
  test.setTimeout(120_000)
  const password = 'e2e-password-123'
  await page.goto('/')
  await expect(page).toHaveURL(/login/)
  await page.getByRole('link', { name: 'Đăng ký' }).click()
  await page.getByLabel('Tên hiển thị').fill('Người thử')
  await page.getByLabel('Email').fill(`e2e-${Date.now()}@example.com`)
  await page.getByLabel('Mật khẩu').fill(password)
  await page.getByRole('button', { name: 'Tạo tài khoản' }).click()
  await expect(page.getByRole('heading', { name: 'Chào Người thử' })).toBeVisible()

  // Tải lại trang: phiên được khôi phục từ cookie HttpOnly.
  await page.reload()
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
  await page.getByText('Xóa tài khoản').click()
  await page.getByLabel('Nhập mật khẩu để xác nhận').fill(password)
  await page.getByRole('button', { name: 'Xóa vĩnh viễn tài khoản' }).click()
  await expect(page.getByRole('heading', { name: 'Đăng nhập' })).toBeVisible()
})
