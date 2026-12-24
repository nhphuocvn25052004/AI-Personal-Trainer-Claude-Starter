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

export const api = createClient<paths>({
  baseUrl: `${location.origin}/api`,
  // Gọi qua hàm để dùng fetch hiện tại, vì test thay fetch sau khi module được nạp.
  fetch: (request) => fetch(request),
})

/** Đổi kết quả openapi-fetch thành giá trị, hoặc ném ApiError. */
export async function unwrap<T>(
  call: Promise<{ data?: T; error?: unknown; response: Response }>,
): Promise<T> {
  let result
  try {
    result = await call
  } catch {
    throw new ApiError('network')
  }
  if (!result.response.ok) {
    const code = (result.error as Partial<Schemas['ErrorResponse']> | undefined)?.error?.code
    throw new ApiError(code ?? 'unavailable')
  }
  return result.data as T
}
