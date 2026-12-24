import { create } from 'zustand';

import {
  ApiError,
  api,
  clearTokens,
  readRefreshToken,
  refreshSession,
  saveTokens,
  setSessionLostHandler,
  unwrap,
} from './api/client';

type AuthState = { status: 'loading' | 'guest' | 'user' | 'error' };

export const useAuth = create<AuthState>(() => ({ status: 'loading' }));

setSessionLostHandler(() => useAuth.setState({ status: 'guest' }));

/** Khôi phục phiên khi mở ứng dụng. */
export async function restoreSession() {
  useAuth.setState({ status: 'loading' });
  try {
    useAuth.setState({ status: (await refreshSession()) ? 'user' : 'guest' });
  } catch {
    // Mất mạng không có nghĩa là hết phiên: giữ refresh token để thử lại.
    useAuth.setState({ status: 'error' });
  }
}

export async function login(email: string, password: string) {
  await saveTokens(
    await unwrap(api.POST('/v1/auth/login', { body: { email, password, client: 'mobile' } })),
  );
  useAuth.setState({ status: 'user' });
}

export async function register(email: string, password: string, displayName: string) {
  const body = { email, password, display_name: displayName, client: 'mobile' } as const;
  await saveTokens(await unwrap(api.POST('/v1/auth/register', { body })));
  useAuth.setState({ status: 'user' });
}

export async function forgetSession() {
  await clearTokens();
  useAuth.setState({ status: 'guest' });
}

export async function logout() {
  const refreshToken = await readRefreshToken();
  try {
    await unwrap(
      api.POST('/v1/auth/logout', { body: { refresh_token: refreshToken ?? undefined } }),
    );
  } catch (error) {
    // 401 nghĩa là phiên đã hết; các lỗi khác phải báo vì phiên trên máy chủ vẫn còn hiệu lực.
    if (!(error instanceof ApiError && error.code === 'unauthorized')) throw error;
  }
  await forgetSession();
}
