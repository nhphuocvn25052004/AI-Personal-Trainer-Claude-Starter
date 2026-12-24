import { useEffect, useRef } from 'react'

import { usePoseLandmarker, type PoseState } from './usePoseLandmarker'

const hints: Record<PoseState, string> = {
  loading: 'Đang tải bộ nhận diện…',
  no_person: 'Chưa thấy người. Hãy đứng trọn trong khung hình.',
  partial: 'Chưa thấy rõ vai, hông, gối và cổ chân. Hãy lùi xa camera.',
  tracking: 'Đã thấy người.',
  failed: 'Không hiển thị được khung xương. Bạn vẫn quay và phân tích được.',
}

/** Khung xương chỉ là lớp phủ để căn vị trí; video được quay không chứa nó. */
export function CameraPreview({ stream }: { stream: MediaStream }) {
  const video = useRef<HTMLVideoElement>(null)
  const overlay = useRef<HTMLCanvasElement>(null)
  const skeleton = useRef<HTMLCanvasElement>(null)
  const pose = usePoseLandmarker(video, overlay, skeleton)
  useEffect(() => {
    if (video.current) video.current.srcObject = stream
  }, [stream])
  return (
    <>
      <div className="live">
        <div className="camera">
          <video ref={video} autoPlay muted playsInline aria-label="Hình ảnh từ camera" />
          <canvas ref={overlay} aria-hidden="true" />
        </div>
        <div className="camera skeleton">
          <canvas ref={skeleton} role="img" aria-label="Khung xương mô phỏng chuyển động" />
          <span aria-hidden="true">Khung xương</span>
        </div>
      </div>
      <p role="status" className="muted">
        {hints[pose]}
      </p>
    </>
  )
}
