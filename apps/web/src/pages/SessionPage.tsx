import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState, type FormEvent } from 'react'
import { Link, useParams } from 'react-router'

import { api, unwrap, type Schemas } from '../api/client'
import { Field } from '../components/Field'
import { QueryView } from '../components/QueryView'
import { errorMessage, formatDateTime, formatNumber, sessionStatus } from '../messages'
import { useExercises } from '../queries'

function useSessionMutation<V>(id: string, mutationFn: (input: V) => Promise<Schemas['Session']>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn,
    onSuccess: async (session) => {
      queryClient.setQueryData(['sessions', id], session)
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['sessions'] }),
        queryClient.invalidateQueries({ queryKey: ['progress'] }),
      ])
    },
  })
}

function AddSet({ sessionId }: { sessionId: string }) {
  const exercises = useExercises()
  const [exerciseId, setExerciseId] = useState('')
  const [reps, setReps] = useState('')
  const [weight, setWeight] = useState('')
  const add = useSessionMutation(sessionId, (body: Schemas['NewSet']) =>
    unwrap(api.POST('/v1/sessions/{id}/sets', { params: { path: { id: sessionId } }, body })),
  )
  return (
    <QueryView query={exercises}>
      {({ items }) => {
        const selected = exerciseId || (items[0]?.id ?? '')
        function submit(event: FormEvent) {
          event.preventDefault()
          add.mutate({
            exercise_id: selected,
            reps: Number(reps),
            weight_kg: weight === '' ? null : Number(weight),
          })
        }
        return (
          <form className="card inline-form" onSubmit={submit}>
            <h2>Thêm hiệp</h2>
            <div className="field">
              <label htmlFor="exercise">Bài tập</label>
              <select
                id="exercise"
                value={selected}
                onChange={(e) => setExerciseId(e.target.value)}
              >
                {items.map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.name}
                  </option>
                ))}
              </select>
            </div>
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
            <button type="submit" className="primary" disabled={add.isPending}>
              Thêm hiệp
            </button>
            {add.isError && (
              <p role="alert" className="field-error">
                {errorMessage(add.error)}
              </p>
            )}
          </form>
        )
      }}
    </QueryView>
  )
}

export function SessionPage() {
  const id = useParams().id ?? ''
  const query = useQuery({
    queryKey: ['sessions', id],
    queryFn: () => unwrap(api.GET('/v1/sessions/{id}', { params: { path: { id } } })),
  })
  const end = useSessionMutation(id, (status: 'completed' | 'cancelled') =>
    unwrap(api.POST('/v1/sessions/{id}/end', { params: { path: { id } }, body: { status } })),
  )
  const removeSet = useSessionMutation(id, (setID: string) =>
    unwrap(api.DELETE('/v1/sessions/{id}/sets/{setID}', { params: { path: { id, setID } } })),
  )
  const failure = end.error ?? removeSet.error

  return (
    <QueryView query={query}>
      {(session) => {
        const active = session.status === 'in_progress'
        return (
          <>
            <h1>Buổi tập</h1>
            <p className="muted">
              {formatDateTime(session.started_at)} · {sessionStatus[session.status]}
            </p>
            {session.sets.length === 0 ? (
              <p>Chưa ghi hiệp nào.</p>
            ) : (
              <div className="table-scroll">
                <table>
                  <thead>
                    <tr>
                      <th scope="col">Bài tập</th>
                      <th scope="col">Hiệp</th>
                      <th scope="col">Số lần</th>
                      <th scope="col">Mức tạ</th>
                      <th scope="col">Chi tiết</th>
                    </tr>
                  </thead>
                  <tbody>
                    {session.sets.map((set) => (
                      <tr key={set.id}>
                        <th scope="row">{set.exercise_name}</th>
                        <td>{set.set_number}</td>
                        <td>{set.reps}</td>
                        <td>
                          {set.weight_kg === null ? '–' : `${formatNumber(set.weight_kg)} kg`}
                        </td>
                        <td>
                          {set.analysis_id && (
                            <Link to={`/analyses/${set.analysis_id}`}>Phân tích</Link>
                          )}{' '}
                          {active && (
                            <button
                              type="button"
                              className="quiet"
                              aria-label={`Xóa hiệp ${set.set_number} ${set.exercise_name}`}
                              disabled={removeSet.isPending}
                              onClick={() => removeSet.mutate(set.id)}
                            >
                              Xóa
                            </button>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
            {failure && (
              <p role="alert" className="notice error">
                {errorMessage(failure)}
              </p>
            )}
            {active && (
              <>
                <AddSet sessionId={id} />
                <div className="actions">
                  <button
                    type="button"
                    className="primary"
                    disabled={end.isPending}
                    onClick={() => end.mutate('completed')}
                  >
                    Hoàn thành buổi tập
                  </button>
                  <Link className="button" to="/train">
                    Phân tích squat
                  </Link>
                  <button
                    type="button"
                    className="quiet"
                    disabled={end.isPending}
                    onClick={() => end.mutate('cancelled')}
                  >
                    Hủy buổi tập
                  </button>
                </div>
              </>
            )}
          </>
        )
      }}
    </QueryView>
  )
}
