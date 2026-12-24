import * as SecureStore from 'expo-secure-store';
import createClient from 'openapi-fetch';

import type { components, paths } from './schema';

export type Schemas = components['schemas'];

/** Lỗi API theo contract; `code` ổn định để giao diện chọn thông báo. */
export class ApiError extends Error {
  readonly code: string;
  constructor(code: string) {
    super(code);
    this.code = code;
  }
}

export function apiUrl(path: string): string {
  const baseUrl = process.env.EXPO_PUBLIC_API_URL;
  if (!baseUrl) throw new Error('EXPO_PUBLIC_API_URL is not set');
  return baseUrl + path;
}

// Refresh token nằm trong Keychain/Keystore; access token chỉ nằm trong bộ nhớ.
const REFRESH_KEY = 'refresh_token';
let accessToken: string | null = null;
let onSessionLost = () => {};
let refreshing: Promise<boolean> | null = null;

export function setSessionLostHandler(handler: () => void) {
  onSessionLost = handler;
}

export const readRefreshToken = () => SecureStore.getItemAsync(REFRESH_KEY);

export async function saveTokens(tokens: Schemas['Tokens']) {
  if (!tokens.refresh_token) throw new ApiError('unavailable');
  await SecureStore.setItemAsync(REFRESH_KEY, tokens.refresh_token);
  accessToken = tokens.access_token;
}

export async function clearTokens() {
  accessToken = null;
  await SecureStore.deleteItemAsync(REFRESH_KEY);
}

async function requestNewToken(): Promise<boolean> {
  const refreshToken = await readRefreshToken();
  if (!refreshToken) return false;
  let response;
  try {
    response = await fetch(apiUrl('/v1/auth/refresh'), {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ refresh_token: refreshToken }),
    });
  } catch {
    throw new ApiError('network');
  }
  if (response.status === 401) {
    await clearTokens();
    return false;
  }
  if (!response.ok) throw new ApiError('unavailable');
  await saveTokens((await response.json()) as Schemas['Tokens']);
  return true;
}

/** Lấy access token mới. Refresh token chỉ dùng được một lần nên không được gọi song song. */
export function refreshSession(): Promise<boolean> {
  refreshing ??= requestNewToken().finally(() => {
    refreshing = null;
  });
  return refreshing;
}

export function errorCode(body: string): string {
  try {
    return (JSON.parse(body) as Schemas['ErrorResponse']).error.code;
  } catch {
    return 'unavailable';
  }
}

/** Gửi request kèm access token; nếu token hết hạn thì làm mới rồi gửi lại một lần. */
export async function withSession<T>(
  send: (headers: Record<string, string>) => Promise<T>,
  isExpired: (result: T) => Promise<boolean>,
): Promise<T> {
  const usedToken = accessToken;
  if (!usedToken) return send({});
  const result = await send({ Authorization: `Bearer ${usedToken}` });
  if (!(await isExpired(result))) return result;
  if (accessToken === usedToken && !(await refreshSession())) {
    onSessionLost();
    return result;
  }
  return send({ Authorization: `Bearer ${accessToken}` });
}

const authorizedFetch = (request: Request) =>
  withSession(
    (headers) => {
      const attempt = request.clone();
      for (const [name, value] of Object.entries(headers)) attempt.headers.set(name, value);
      return fetch(attempt);
    },
    // invalid_credentials (sai mật khẩu khi xóa tài khoản) không phải là hết phiên.
    async (response) =>
      response.status === 401 && errorCode(await response.clone().text()) === 'unauthorized',
  );

export const api = createClient<paths>({
  baseUrl: process.env.EXPO_PUBLIC_API_URL,
  fetch: authorizedFetch,
});

/** Đổi kết quả openapi-fetch thành giá trị, hoặc ném ApiError. */
export async function unwrap<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  let result;
  try {
    result = await call;
  } catch (error) {
    if (error instanceof ApiError) throw error;
    throw new ApiError('network');
  }
  if (!result.response.ok) {
    if (result.response.status === 429) throw new ApiError('rate_limited');
    const code = (result.error as Partial<Schemas['ErrorResponse']> | undefined)?.error?.code;
    throw new ApiError(code ?? 'unavailable');
  }
  return result.data as T;
}
