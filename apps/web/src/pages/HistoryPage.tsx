import { useInfiniteQuery } from '@tanstack/react-query'
import type { ReactNode } from 'react'
import { Link } from 'react-router'

import { api, unwrap } from '../api/client'
import { errorMessage, formatDateTime, sessionStatus } from '../messages'

type Page<T> = { items: T[]; next_cursor: string | null }

function PagedList<T extends { id: string }>({
  queryKey,
  load,
  empty,
  children,
}: {
  queryKey: string[]
  load: (cursor?: string) => Promise<Page<T>>
  empty: string
  children: (item: T) => ReactNode
}) {
  const query = useInfiniteQuery({
    queryKey,
    queryFn: ({ pageParam }) => load(pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (page) => page.next_cursor ?? undefined,
  })
  const items = query.data?.pages.flatMap((page) => page.items) ?? []
  return (
    <>
      {query.isPending && <p role="status">Đang tải…</p>}
      {query.isSuccess && items.length === 0 && <p>{empty}</p>}
      <ul className="list">
        {items.map((item) => (
          <li key={item.id} className="row">
            {children(item)}
          </li>
        ))}
      </ul>
      {query.isError && (
        <p role="alert" className="notice error">
          {errorMessage(query.error)}
        </p>
      )}
      {(query.hasNextPage || query.isError) && (
        <button
          type="button"
          disabled={query.isFetching}
          onClick={() => void (query.data ? query.fetchNextPage() : query.refetch())}
        >
          {query.isError ? 'Thử lại' : 'Xem thêm'}
        </button>
      )}
    </>
  )
}

export function HistoryPage() {
  return (
    <>
      <h1>Lịch sử</h1>
      <section aria-labelledby="sessions-title">
        <h2 id="sessions-title">Buổi tập</h2>
        <PagedList
          queryKey={['sessions', 'list']}
          empty="Chưa có buổi tập nào."
          load={(cursor) => unwrap(api.GET('/v1/sessions', { params: { query: { cursor } } }))}
        >
          {(session) => (
            <>
              <Link to={`/sessions/${session.id}`}>{formatDateTime(session.started_at)}</Link>
              <span className="muted">
                {sessionStatus[session.status]} · {session.set_count} hiệp · {session.total_reps}{' '}
                lần
              </span>
            </>
          )}
        </PagedList>
      </section>
      <section aria-labelledby="analyses-title">
        <h2 id="analyses-title">Kết quả phân tích</h2>
        <PagedList
          queryKey={['analyses', 'list']}
          empty="Chưa có kết quả phân tích nào."
          load={(cursor) => unwrap(api.GET('/v1/analyses', { params: { query: { cursor } } }))}
        >
          {(analysis) => (
            <>
              <Link to={`/analyses/${analysis.id}`}>
                {analysis.exercise_name}, {formatDateTime(analysis.created_at)}
              </Link>
              <span className="muted">
                {analysis.status === 'completed'
                  ? `${analysis.rep_count} lần${analysis.mean_rom_deg === null ? '' : ` · biên độ gối ${Math.round(analysis.mean_rom_deg)}°`}`
                  : 'Không đủ dữ liệu'}
              </span>
            </>
          )}
        </PagedList>
      </section>
    </>
  )
}
