import type { UseQueryResult } from '@tanstack/react-query'
import type { ReactNode } from 'react'

import { errorMessage } from '../messages'

/** Trạng thái tải và lỗi dùng chung cho mọi trang đọc dữ liệu. */
export function QueryView<T>({
  query,
  children,
}: {
  query: UseQueryResult<T>
  children: (data: T) => ReactNode
}) {
  if (query.data !== undefined) return children(query.data)
  if (query.isError) {
    return (
      <div role="alert" className="notice error">
        <p>{errorMessage(query.error)}</p>
        <button type="button" onClick={() => void query.refetch()}>
          Thử lại
        </button>
      </div>
    )
  }
  return (
    <p role="status" className="muted">
      Đang tải…
    </p>
  )
}
