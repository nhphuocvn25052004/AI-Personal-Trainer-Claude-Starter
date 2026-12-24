import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router'

import { api, unwrap } from '../api/client'
import { QueryView } from '../components/QueryView'
import { muscles } from '../messages'
import { useExercises } from '../queries'

const muscleNames = (groups: string[]) => groups.map((m) => muscles[m] ?? m).join(', ')

export function ExercisesPage() {
  return (
    <>
      <h1>Bài tập</h1>
      <QueryView query={useExercises()}>
        {({ items }) =>
          items.length === 0 ? (
            <p>Chưa có bài tập nào.</p>
          ) : (
            <ul className="list">
              {items.map((e) => (
                <li key={e.id} className="card">
                  <h2>
                    <Link to={`/exercises/${e.slug}`}>{e.name}</Link>
                  </h2>
                  <p>{e.description}</p>
                  <p className="muted">
                    Nhóm cơ: {muscleNames(e.muscle_groups)}
                    {e.analysis_supported && ' · Có phân tích video'}
                  </p>
                </li>
              ))}
            </ul>
          )
        }
      </QueryView>
    </>
  )
}

export function ExercisePage() {
  const slug = useParams().slug ?? ''
  const query = useQuery({
    queryKey: ['exercises', slug],
    queryFn: () => unwrap(api.GET('/v1/exercises/{slug}', { params: { path: { slug } } })),
  })
  return (
    <QueryView query={query}>
      {(e) => (
        <>
          <h1>{e.name}</h1>
          <p>{e.description}</p>
          <p className="muted">Nhóm cơ: {muscleNames(e.muscle_groups)}</p>
          <h2>Cách thực hiện</h2>
          <ol>
            {e.instructions.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
          {e.analysis_supported ? (
            <Link className="button primary" to="/train">
              Phân tích video
            </Link>
          ) : (
            <p className="muted">
              Bài này chưa hỗ trợ phân tích video. Bạn vẫn ghi được vào buổi tập.
            </p>
          )}
        </>
      )}
    </QueryView>
  )
}
