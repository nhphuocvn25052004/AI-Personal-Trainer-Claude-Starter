import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { render } from '@testing-library/react'
import { MemoryRouter } from 'react-router'
import { vi } from 'vitest'

import { App } from '../App'

export type Reply = { status?: number; body?: unknown }
export type Handler = (request: Request) => Reply | Promise<Reply>

/** Thay mạng bằng bảng "METHOD /path" → phản hồi. Gọi tới đường dẫn chưa khai báo là lỗi test. */
export function mockApi(routes: Record<string, Handler>) {
  const calls: string[] = []
  vi.stubGlobal(
    'fetch',
    vi.fn(async (input: Request | string, init?: RequestInit) => {
      const request = new Request(input, init)
      const key = `${request.method} ${new URL(request.url).pathname.replace(/^\/api/, '')}`
      calls.push(key)
      const handler = routes[key]
      if (!handler) throw new Error(`Unexpected request: ${key}`)
      const { status = 200, body } = await handler(request)
      return status === 204 ? new Response(null, { status }) : Response.json(body, { status })
    }),
  )
  return calls
}

export const failure = (status: number, code: string): Reply => ({
  status,
  body: { error: { code, message: 'x', request_id: 'x' } },
})

export function renderApp(path: string) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={[path]}>
        <App />
      </MemoryRouter>
    </QueryClientProvider>,
  )
}
