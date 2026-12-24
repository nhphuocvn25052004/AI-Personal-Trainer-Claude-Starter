import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'

import { StatusPage } from './StatusPage'

function renderWith(fetchImpl: typeof fetch) {
  vi.stubGlobal('fetch', vi.fn(fetchImpl))
  render(
    <QueryClientProvider client={new QueryClient()}>
      <StatusPage />
    </QueryClientProvider>,
  )
}

test('hiển thị trạng thái đang tải', () => {
  renderWith(() => new Promise(() => {}))
  expect(screen.getByRole('status')).toHaveTextContent('Đang kiểm tra')
})

test('hiển thị khi mọi dịch vụ sẵn sàng', async () => {
  renderWith(async () => Response.json({ status: 'ok', checks: { database: 'ok', ai: 'ok' } }))
  expect(await screen.findByText('Tất cả dịch vụ đã sẵn sàng.')).toBeInTheDocument()
  expect(screen.getByText('database: ok')).toBeInTheDocument()
})

test('hiển thị dịch vụ chưa sẵn sàng khi API trả 503', async () => {
  renderWith(async () =>
    Response.json({ status: 'unavailable', checks: { ai: 'unavailable' } }, { status: 503 }),
  )
  expect(await screen.findByText('ai: unavailable')).toBeInTheDocument()
})

test('báo lỗi khi phản hồi sai định dạng', async () => {
  renderWith(async () => Response.json({ unexpected: true }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Không kết nối được')
})
