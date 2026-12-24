import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, useNavigate, useParams } from 'react-router'

import { api, unwrap, type Schemas } from '../api/client'
import { Field } from '../components/Field'
import { QueryView } from '../components/QueryView'
import {
  errorMessage,
  formatDateTime,
  formatNumber,
  notAssessed,
  observations,
  reasons,
} from '../messages'
import { useCurrentSession } from '../queries'

const degrees = (value: number) => `${Math.round(value)}°`

function SaveToSession({ analysis }: { analysis: Schemas['Analysis'] }) {
  const queryClient = useQueryClient()
  const current = useCurrentSession()
  const [reps, setReps] = useState(String(analysis.result.rep_count))
  const [weight, setWeight] = useState('')
  const save = useMutation({
    mutationFn: async () => {
      const session = current.data ?? (await unwrap(api.POST('/v1/sessions', { body: {} })))
      return unwrap(
        api.POST('/v1/sessions/{id}/sets', {
          params: { path: { id: session.id } },
          body: {
            exercise_id: analysis.exercise_id,
            analysis_id: analysis.id,
            reps: Number(reps),
            weight_kg: weight === '' ? null : Number(weight),
          },
        }),
      )
    },
    // Kể cả khi lỗi: buổi tập có thể đã được tạo trước khi ghi hiệp thất bại.
    onSettled: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['sessions'] }),
        queryClient.invalidateQueries({ queryKey: ['analyses', analysis.id] }),
      ]),
  })

  if (analysis.session_id) {
    return (
      <p>
        Đã lưu vào <Link to={`/sessions/${analysis.session_id}`}>buổi tập</Link>.
      </p>
    )
  }
  function submit(event: FormEvent) {
    event.preventDefault()
    save.mutate()
  }
  return (
    <form className="card inline-form" onSubmit={submit}>
      <h2>Lưu vào buổi tập</h2>
      <Field
        label="Số lần lặp"
        type="number"
        min={0}
        max={1000}
        required
        value={reps}
        onChange={(e) => setReps(e.target.value)}
      />
      <Field
        label="Mức tạ (kg, tùy chọn)"
        type="number"
        min={0}
        max={999}
        step="0.25"
        value={weight}
        onChange={(e) => setWeight(e.target.value)}
      />
      <button type="submit" className="primary" disabled={save.isPending || !current.isSuccess}>
        {current.data ? 'Lưu vào buổi đang tập' : 'Bắt đầu buổi tập và lưu'}
      </button>
      {save.isError && (
        <p role="alert" className="field-error">
          {errorMessage(save.error)}
        </p>
      )}
    </form>
  )
}

function Completed({ analysis }: { analysis: Schemas['Analysis'] }) {
  const { result } = analysis
  return (
    <>
      <dl className="stats">
        <div>
          <dt>Số lần lặp</dt>
          <dd>{result.rep_count}</dd>
        </div>
        {result.summary && (
          <>
            <div>
              <dt>Góc gối thấp nhất (TB)</dt>
              <dd>{degrees(result.summary.mean_min_knee_angle_deg)}</dd>
            </div>
            <div>
              <dt>Biên độ gối (TB)</dt>
              <dd>{degrees(result.summary.mean_knee_rom_deg)}</dd>
            </div>
            <div>
              <dt>Thân nghiêng nhất (TB)</dt>
              <dd>{degrees(result.summary.mean_max_trunk_lean_deg)}</dd>
            </div>
          </>
        )}
      </dl>

      <h2>Nhận xét</h2>
      {result.observations.length === 0 ? (
        <p>Mọi lần lặp đều xuống ngang gối và duỗi hết gối khi đứng lên.</p>
      ) : (
        <ul>
          {result.observations.map((o) => (
            <li key={o.code}>
              {observations[o.code]}: lần {o.rep_indexes.join(', ')}
            </li>
          ))}
        </ul>
      )}

      <SaveToSession analysis={analysis} />

      <h2>Từng lần lặp</h2>
      <div className="table-scroll">
        <table>
          <thead>
            <tr>
              <th scope="col">Lần</th>
              <th scope="col">Thời lượng</th>
              <th scope="col">Góc gối thấp nhất</th>
              <th scope="col">Góc hông thấp nhất</th>
              <th scope="col">Thân nghiêng nhất</th>
              <th scope="col">Hông ngang gối</th>
            </tr>
          </thead>
          <tbody>
            {result.reps.map((rep) => (
              <tr key={rep.index}>
                <th scope="row">{rep.index}</th>
                <td>{formatNumber(rep.end_s - rep.start_s)} giây</td>
                <td>{degrees(rep.min_knee_angle_deg)}</td>
                <td>{degrees(rep.min_hip_angle_deg)}</td>
                <td>{degrees(rep.max_trunk_lean_deg)}</td>
                <td>{rep.reached_parallel ? 'Có' : 'Chưa'}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </>
  )
}

export function AnalysisPage() {
  const id = useParams().id ?? ''
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const query = useQuery({
    queryKey: ['analyses', id],
    queryFn: () => unwrap(api.GET('/v1/analyses/{id}', { params: { path: { id } } })),
  })
  const remove = useMutation({
    mutationFn: () => unwrap(api.DELETE('/v1/analyses/{id}', { params: { path: { id } } })),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['analyses', 'list'] })
      await navigate('/history')
    },
  })
  return (
    <QueryView query={query}>
      {(analysis) => (
        <>
          <h1>Kết quả {analysis.exercise_name}</h1>
          <p className="muted">{formatDateTime(analysis.created_at)}</p>
          {analysis.result.reason ? (
            <div className="notice" role="status">
              <h2>Không đủ dữ liệu để đánh giá</h2>
              <p>{reasons[analysis.result.reason]}</p>
              <Link className="button" to="/train">
                Thử video khác
              </Link>
            </div>
          ) : (
            <Completed analysis={analysis} />
          )}
          <p className="muted small">
            Góc khớp được ước lượng từ video 2D nên có sai số, và các ngưỡng nhận xét chưa được
            chuyên gia kiểm định. Hệ thống không đánh giá{' '}
            {analysis.result.not_assessed.map((code) => notAssessed[code]).join(', ')}. Đây không
            phải tư vấn y tế.
          </p>
          <button
            type="button"
            className="quiet"
            disabled={remove.isPending}
            onClick={() => remove.mutate()}
          >
            Xóa kết quả này
          </button>
          {remove.isError && (
            <p role="alert" className="field-error">
              {errorMessage(remove.error)}
            </p>
          )}
        </>
      )}
    </QueryView>
  )
}
