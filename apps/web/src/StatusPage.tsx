import { useQuery } from '@tanstack/react-query'

import { fetchReadiness } from './readiness'

export function StatusPage() {
  const { data, isPending, isError } = useQuery({
    queryKey: ['readiness'],
    queryFn: ({ signal }) => fetchReadiness(signal),
    retry: false,
  })

  return (
    <main>
      <h1>AI Personal Trainer</h1>
      {isPending && <p role="status">Đang kiểm tra dịch vụ…</p>}
      {isError && <p role="alert">Không kết nối được tới API.</p>}
      {data && (
        <>
          <p role="status">
            {data.status === 'ok' ? 'Tất cả dịch vụ đã sẵn sàng.' : 'Một số dịch vụ chưa sẵn sàng.'}
          </p>
          <ul>
            {Object.entries(data.checks).map(([name, status]) => (
              <li key={name}>
                {name}: {status}
              </li>
            ))}
          </ul>
        </>
      )}
    </main>
  )
}
