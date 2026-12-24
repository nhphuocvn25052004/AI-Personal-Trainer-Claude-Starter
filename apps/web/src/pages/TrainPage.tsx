import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router'

import { api, unwrap } from '../api/client'
import { COUNTDOWN_S, useRecorder } from '../components/useRecorder'
import { errorMessage } from '../messages'

const MAX_BYTES = 50 * 1024 * 1024

function CameraPreview({ stream }: { stream: MediaStream }) {
  const ref = useRef<HTMLVideoElement>(null)
  useEffect(() => {
    if (ref.current) ref.current.srcObject = stream
  }, [stream])
  return <video ref={ref} autoPlay muted playsInline aria-label="Hình ảnh từ camera" />
}

function VideoPreview({ file }: { file: File }) {
  const url = useMemo(() => URL.createObjectURL(file), [file])
  useEffect(() => () => URL.revokeObjectURL(url), [url])
  return <video src={url} controls muted playsInline aria-label="Video sẽ được phân tích" />
}

export function TrainPage() {
  const [video, setVideo] = useState<File | null>(null)
  const [consent, setConsent] = useState(false)
  const camera = useRecorder(setVideo)
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const analyze = useMutation({
    mutationFn: (file: File) =>
      unwrap(
        api.POST('/v1/analyses', {
          body: { exercise: 'squat', consent: 'true', video: '' },
          bodySerializer: () => {
            const form = new FormData()
            form.set('exercise', 'squat')
            form.set('consent', 'true')
            form.set('video', file)
            return form
          },
        }),
      ),
    onSuccess: async (analysis) => {
      queryClient.setQueryData(['analyses', analysis.id], analysis)
      await queryClient.invalidateQueries({ queryKey: ['analyses', 'list'] })
      await navigate(`/analyses/${analysis.id}`)
    },
  })

  function choose(file: File | null) {
    analyze.reset()
    setVideo(file)
  }
  const tooLarge = video !== null && video.size > MAX_BYTES

  return (
    <>
      <h1>Phân tích squat</h1>
      <ul className="tips">
        <li>Đặt camera ngang hông, quay từ bên hông của bạn.</li>
        <li>Lùi đủ xa để thấy trọn người từ đầu đến bàn chân.</li>
        <li>Đứng thẳng trước khi bắt đầu và sau khi kết thúc. Video tối đa 60 giây.</li>
      </ul>

      <section className="card" aria-label="Video">
        {video ? (
          <>
            <VideoPreview file={video} />
            <button type="button" disabled={analyze.isPending} onClick={() => choose(null)}>
              Chọn video khác
            </button>
          </>
        ) : camera.stream ? (
          <>
            <CameraPreview stream={camera.stream} />
            <p role="status" className="recorder-status">
              {camera.state === 'countdown' && `Bắt đầu sau ${COUNTDOWN_S - camera.seconds} giây`}
              {camera.state === 'recording' && `Đang quay: ${camera.seconds} giây`}
            </p>
            <div className="actions">
              {camera.state === 'ready' && (
                <button type="button" className="primary" onClick={camera.start}>
                  Bắt đầu quay
                </button>
              )}
              {camera.state === 'recording' && (
                <button type="button" className="primary" onClick={camera.stop}>
                  Dừng quay
                </button>
              )}
              {camera.state !== 'recording' && (
                <button type="button" onClick={camera.cancel}>
                  Tắt camera
                </button>
              )}
            </div>
          </>
        ) : (
          <>
            {camera.state === 'denied' && (
              <p role="alert" className="notice error">
                Trình duyệt chưa được phép dùng camera. Hãy cấp quyền trong cài đặt trang, hoặc tải
                video lên.
              </p>
            )}
            {camera.state === 'unavailable' && (
              <p role="alert" className="notice error">
                Không dùng được camera trên thiết bị này. Bạn có thể tải video lên.
              </p>
            )}
            <div className="actions">
              <button
                type="button"
                className="primary"
                disabled={camera.state === 'opening'}
                onClick={() => void camera.open()}
              >
                Mở camera
              </button>
              <label className="button">
                Tải video lên
                <input
                  type="file"
                  accept="video/*"
                  className="visually-hidden"
                  onChange={(e) => choose(e.target.files?.[0] ?? null)}
                />
              </label>
            </div>
          </>
        )}
      </section>

      {video && (
        <section className="card" aria-label="Gửi phân tích">
          <label className="checkbox">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
            />
            Tôi đồng ý gửi video này lên máy chủ để phân tích. Video bị xóa ngay sau khi xử lý, chỉ
            kết quả được lưu.
          </label>
          {tooLarge && (
            <p role="alert" className="field-error">
              Video lớn quá 50 MB.
            </p>
          )}
          {analyze.isError && (
            <p role="alert" className="notice error">
              {errorMessage(analyze.error)}
            </p>
          )}
          {analyze.isPending && <p role="status">Đang phân tích, có thể mất đến một phút…</p>}
          <button
            type="button"
            className="primary"
            disabled={!consent || tooLarge || analyze.isPending}
            onClick={() => analyze.mutate(video)}
          >
            Phân tích
          </button>
        </section>
      )}
    </>
  )
}
