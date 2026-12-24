import createClient from 'openapi-fetch'

import type { components, paths } from './schema'

export type Schemas = components['schemas']

/** Lỗi API theo contract; `code` ổn định để giao diện chọn thông báo. */
export class ApiError extends Error {
  readonly code: string
  constructor(code: string) {
    super(code)
    this.code = code
  }
}

// Access token chỉ nằm trong bộ nhớ; refresh token nằm trong cookie HttpOnly mà JavaScript không đọc được.
let accessToken: string | null = null
let onSessionLost = () => {}
let refreshing: Promise<boolean> | null = null

export function setAccessToken(token: string | null) {
  accessToken = token
}

export function setSessionLostHandler(handler: () => void) {
  onSessionLost = handler
}

async function requestNewToken(): Promise<boolean> {
  const response = await fetch(`${location.origin}/api/v1/auth/refresh`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: '{}',
  })
  if (response.status === 401) return false
  if (!response.ok) throw new ApiError('unavailable')
  const tokens = (await response.json()) as Schemas['Tokens']
  accessToken = tokens.access_token
  return true
}

/**
 * Lấy access token mới. Refresh token chỉ dùng được một lần, nên trong một tab chỉ có một lần gọi,
 * và giữa các tab phải xếp hàng bằng Web Locks.
 */
export function refreshSession(): Promise<boolean> {
  refreshing ??= (
    'locks' in navigator
      ? navigator.locks.request('refresh-session', requestNewToken)
      : requestNewToken()
  ).finally(() => {
    refreshing = null
  })
  return refreshing
}

async function authorizedFetch(request: Request): Promise<Response> {
  const usedToken = accessToken
  if (!usedToken) return fetch(request)

  const retry = request.clone()
  request.headers.set('Authorization', `Bearer ${usedToken}`)
  const response = await fetch(request)
  if (response.status !== 401) return response
  // invalid_credentials (ví dụ sai mật khẩu khi xóa tài khoản) không phải là hết phiên.
  const body = (await response.clone().json()) as Schemas['ErrorResponse']
  if (body.error.code !== 'unauthorized') return response

  if (accessToken === usedToken && !(await refreshSession())) {
    accessToken = null
    onSessionLost()
    return response
  }
  retry.headers.set('Authorization', `Bearer ${accessToken}`)
  return fetch(retry)
}

export const api = createClient<paths>({
  baseUrl: `${location.origin}/api`,
  fetch: authorizedFetch,
})

/** Đổi kết quả openapi-fetch thành giá trị, hoặc ném ApiError. */
export async function unwrap<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  let result
  try {
    result = await call
  } catch (error) {
    if (error instanceof ApiError) throw error
    throw new ApiError('network')
  }
  if (!result.response.ok) {
    if (result.response.status === 429) throw new ApiError('rate_limited')
    const code = (result.error as Partial<Schemas['ErrorResponse']> | undefined)?.error?.code
    throw new ApiError(code ?? 'unavailable')
  }
  return result.data as T
}
