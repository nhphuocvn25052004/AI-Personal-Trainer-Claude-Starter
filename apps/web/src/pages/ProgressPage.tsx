import { useState } from 'react'

import { QueryView } from '../components/QueryView'
import { WeeklyChart } from '../components/WeeklyChart'
import { formatNumber, formatWeek } from '../messages'
import { useProgress } from '../queries'

const metrics = {
  reps: { label: 'Số lần lặp', unit: 'lần' },
  sessions: { label: 'Buổi tập', unit: 'buổi' },
  volume_kg: { label: 'Khối lượng (lần × kg)', unit: 'kg' },
} as const
type Metric = keyof typeof metrics

export function ProgressPage() {
  const [weeks, setWeeks] = useState(8)
  const [metric, setMetric] = useState<Metric>('reps')
  const progress = useProgress(weeks)
  const { label, unit } = metrics[metric]
  return (
    <>
      <h1>Tiến độ</h1>
      <div className="filters">
        <div className="field">
          <label htmlFor="metric">Chỉ số</label>
          <select id="metric" value={metric} onChange={(e) => setMetric(e.target.value as Metric)}>
            {Object.entries(metrics).map(([key, m]) => (
              <option key={key} value={key}>
                {m.label}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label htmlFor="weeks">Khoảng thời gian</label>
          <select id="weeks" value={weeks} onChange={(e) => setWeeks(Number(e.target.value))}>
            <option value={8}>8 tuần</option>
            <option value={26}>26 tuần</option>
            <option value={52}>52 tuần</option>
          </select>
        </div>
      </div>
      <QueryView query={progress}>
        {({ items }) =>
          items.every((w) => w.sessions === 0) ? (
            <p>Chưa có buổi tập nào hoàn thành trong khoảng thời gian này.</p>
          ) : (
            <>
              <section className="card" aria-labelledby="chart-title">
                <h2 id="chart-title">{label} mỗi tuần</h2>
                <WeeklyChart
                  unit={unit}
                  data={items.map((w) => ({ weekStart: w.week_start, value: w[metric] }))}
                />
              </section>
              <details>
                <summary>Xem bảng số liệu</summary>
                <div className="table-scroll">
                  <table>
                    <thead>
                      <tr>
                        <th scope="col">Tuần từ</th>
                        <th scope="col">Buổi</th>
                        <th scope="col">Hiệp</th>
                        <th scope="col">Số lần</th>
                        <th scope="col">Khối lượng (kg)</th>
                      </tr>
                    </thead>
                    <tbody>
                      {items.map((w) => (
                        <tr key={w.week_start}>
                          <th scope="row">{formatWeek(w.week_start)}</th>
                          <td>{w.sessions}</td>
                          <td>{w.sets}</td>
                          <td>{formatNumber(w.reps)}</td>
                          <td>{formatNumber(w.volume_kg)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </details>
              <p className="muted small">Chỉ tính các buổi tập đã hoàn thành.</p>
            </>
          )
        }
      </QueryView>
    </>
  )
}
