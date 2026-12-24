import { beforeEach, expect, test, vi } from 'vitest'

import { failure, mockApi } from '../test/render'
import { api, setAccessToken, setSessionLostHandler, unwrap } from './client'

const lost = vi.fn()
beforeEach(() => {
  lost.mockReset()
  setSessionLostHandler(lost)
  setAccessToken('old')
})

const bearer = (request: Request) => request.headers.get('Authorization')
const needsNewToken = (body: unknown) => (request: Request) =>
  bearer(request) === 'Bearer new' ? { body } : failure(401, 'unauthorized')

test('token hết hạn: làm mới đúng một lần cho nhiều request rồi gửi lại', async () => {
  const calls = mockApi({
    'GET /v1/me': needsNewToken({ id: 'u' }),
    'GET /v1/exercises': needsNewToken({ items: [], next_cursor: null }),
    'POST /v1/auth/refresh': () => ({ body: { access_token: 'new', expires_in: 900 } }),
  })
  const [me] = await Promise.all([
    unwrap(api.GET('/v1/me')),
    unwrap(api.GET('/v1/exercises')),
    unwrap(api.GET('/v1/me')),
  ])
  expect(me.id).toBe('u')
  expect(calls.filter((c) => c === 'POST /v1/auth/refresh')).toHaveLength(1)
  expect(lost).not.toHaveBeenCalled()
})

test('gửi lại giữ nguyên nội dung request', async () => {
  const bodies: unknown[] = []
  mockApi({
    'POST /v1/sessions': async (request) => {
      bodies.push(await request.clone().json())
      return needsNewToken({ id: 's' })(request)
    },
    'POST /v1/auth/refresh': () => ({ body: { access_token: 'new', expires_in: 900 } }),
  })
  await unwrap(api.POST('/v1/sessions', { body: { workout_id: 'w' } }))
  expect(bodies).toEqual([{ workout_id: 'w' }, { workout_id: 'w' }])
})

test('không làm mới được thì báo mất phiên', async () => {
  mockApi({
    'GET /v1/me': () => failure(401, 'unauthorized'),
    'POST /v1/auth/refresh': () => failure(401, 'unauthorized'),
  })
  await expect(unwrap(api.GET('/v1/me'))).rejects.toMatchObject({ code: 'unauthorized' })
  expect(lost).toHaveBeenCalledOnce()
})

test('sai mật khẩu không bị hiểu là hết phiên', async () => {
  const calls = mockApi({ 'POST /v1/me/deletion': () => failure(401, 'invalid_credentials') })
  const call = unwrap(api.POST('/v1/me/deletion', { body: { password: 'x' } }))
  await expect(call).rejects.toMatchObject({ code: 'invalid_credentials' })
  expect(calls).toHaveLength(1)
  expect(lost).not.toHaveBeenCalled()
})

test('lỗi mạng và lỗi proxy không phải JSON của API', async () => {
  vi.stubGlobal('fetch', () => Promise.reject(new TypeError('offline')))
  await expect(unwrap(api.GET('/v1/me'))).rejects.toMatchObject({ code: 'network' })
  vi.stubGlobal('fetch', async () => new Response('<html>', { status: 502 }))
  await expect(unwrap(api.GET('/v1/me'))).rejects.toMatchObject({ code: 'unavailable' })
})
