import { create } from 'zustand'

import {
  ApiError,
  api,
  refreshSession,
  setAccessToken,
  setSessionLostHandler,
  unwrap,
  type Schemas,
} from './api/client'

type AuthState = { status: 'loading' | 'guest' | 'user' | 'error' }

export const useAuth = create<AuthState>(() => ({ status: 'loading' }))

setSessionLostHandler(() => useAuth.setState({ status: 'guest' }))

/** Khôi phục phiên từ cookie khi mở trang. */
export async function restoreSession() {
  useAuth.setState({ status: 'loading' })
  try {
    useAuth.setState({ status: (await refreshSession()) ? 'user' : 'guest' })
  } catch {
    useAuth.setState({ status: 'error' })
  }
}

function signedIn(tokens: Schemas['Tokens']) {
  setAccessToken(tokens.access_token)
  useAuth.setState({ status: 'user' })
}

export async function login(email: string, password: string) {
  signedIn(await unwrap(api.POST('/v1/auth/login', { body: { email, password, client: 'web' } })))
}

export async function register(email: string, password: string, displayName: string) {
  const body = { email, password, display_name: displayName, client: 'web' } as const
  signedIn(await unwrap(api.POST('/v1/auth/register', { body })))
}

export function forgetSession() {
  setAccessToken(null)
  useAuth.setState({ status: 'guest' })
}

export async function logout() {
  try {
    await unwrap(api.POST('/v1/auth/logout', { body: {} }))
  } catch (error) {
    // 401 nghĩa là phiên đã hết; các lỗi khác phải báo vì cookie vẫn còn hiệu lực.
    if (!(error instanceof ApiError && error.code === 'unauthorized')) throw error
  }
  forgetSession()
}
