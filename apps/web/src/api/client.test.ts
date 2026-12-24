import { expect, test, vi } from 'vitest'

import { failure, mockApi } from '../test/render'
import { api, unwrap } from './client'

test('trả dữ liệu khi thành công và mã lỗi của API khi thất bại', async () => {
  mockApi({
    'GET /v1/me': () => ({ body: { id: 'u' } }),
    'GET /v1/exercises': () => failure(404, 'not_found'),
  })
  expect((await unwrap(api.GET('/v1/me'))).id).toBe('u')
  await expect(unwrap(api.GET('/v1/exercises'))).rejects.toMatchObject({ code: 'not_found' })
})

test('lỗi mạng và lỗi proxy không phải JSON của API', async () => {
  vi.stubGlobal('fetch', () => Promise.reject(new TypeError('offline')))
  await expect(unwrap(api.GET('/v1/me'))).rejects.toMatchObject({ code: 'network' })
  vi.stubGlobal('fetch', async () => new Response('<html>', { status: 502 }))
  await expect(unwrap(api.GET('/v1/me'))).rejects.toMatchObject({ code: 'unavailable' })
})
