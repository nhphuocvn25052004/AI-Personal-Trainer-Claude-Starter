import { Link } from 'react-router'

import { QueryView } from '../components/QueryView'
import { errorMessage, formatDateTime, formatNumber } from '../messages'
import { useCurrentSession, useMe, useProgress, useStartSession } from '../queries'

export function DashboardPage() {
  const me = useMe()
  const current = useCurrentSession()
  const progress = useProgress(1)
  const start = useStartSession()

  return (
    <>
      <h1>{me.data ? `Chào ${me.data.display_name}` : 'Tổng quan'}</h1>
      <section className="card" aria-labelledby="session-title">
        <h2 id="session-title">Buổi tập</h2>
        <QueryView query={current}>
          {(session) =>
            session ? (
              <>
                <p>
                  Đang tập từ {formatDateTime(session.started_at)}, đã ghi {session.set_count} hiệp.
                </p>
                <Link className="button primary" to={`/sessions/${session.id}`}>
                  Tiếp tục buổi tập
                </Link>
              </>
            ) : (
              <>
                <p>Bạn chưa có buổi tập nào đang diễn ra.</p>
                <button
                  type="button"
                  className="primary"
                  disabled={start.isPending}
                  onClick={() => start.mutate()}
                >
                  Bắt đầu buổi tập
                </button>
              </>
            )
          }
        </QueryView>
        {start.isError && (
          <p role="alert" className="field-error">
            {errorMessage(start.error)}
          </p>
        )}
      </section>
      <section className="card" aria-labelledby="week-title">
        <h2 id="week-title">Tuần này</h2>
        <QueryView query={progress}>
          {({ items: [week] }) => (
            <dl className="stats">
              <div>
                <dt>Buổi hoàn thành</dt>
                <dd>{week.sessions}</dd>
              </div>
              <div>
                <dt>Hiệp</dt>
                <dd>{week.sets}</dd>
              </div>
              <div>
                <dt>Số lần lặp</dt>
                <dd>{formatNumber(week.reps)}</dd>
              </div>
            </dl>
          )}
        </QueryView>
      </section>
      <section className="card" aria-labelledby="analyze-title">
        <h2 id="analyze-title">Phân tích squat</h2>
        <p>Quay hoặc tải lên một đoạn video để đếm số lần lặp và đo góc khớp.</p>
        <Link className="button" to="/train">
          Phân tích video
        </Link>
      </section>
    </>
  )
}
