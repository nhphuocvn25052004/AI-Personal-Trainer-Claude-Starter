import { render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { expect, test, vi } from 'vitest'

import { App } from './App'
import { ErrorBoundary } from './ErrorBoundary'

test('đường dẫn lạ hiển thị trang không tìm thấy', () => {
  render(
    <MemoryRouter initialEntries={['/khong-ton-tai']}>
      <App />
    </MemoryRouter>,
  )
  expect(screen.getByRole('heading', { name: 'Không tìm thấy trang' })).toBeInTheDocument()
  expect(screen.getByRole('link', { name: 'Về trang chủ' })).toHaveAttribute('href', '/')
})

test('lỗi render được chặn lại, không lộ chi tiết', () => {
  const consoleError = vi.spyOn(console, 'error').mockImplementation(() => {})
  function Broken(): never {
    throw new Error('chi tiết nội bộ')
  }
  render(
    <ErrorBoundary>
      <Broken />
    </ErrorBoundary>,
  )
  expect(screen.getByRole('alert')).toHaveTextContent('Đã xảy ra lỗi')
  expect(screen.queryByText(/chi tiết nội bộ/)).not.toBeInTheDocument()
  consoleError.mockRestore()
})
