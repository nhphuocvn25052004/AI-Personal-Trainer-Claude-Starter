import type { NormalizedLandmark } from '@mediapipe/tasks-vision'
import wasmLoaderPath from '@mediapipe/tasks-vision/vision_wasm_internal.js?url'
import wasmBinaryPath from '@mediapipe/tasks-vision/vision_wasm_internal.wasm?url'
import { useEffect, useState, type RefObject } from 'react'

import { drawPose, hasSquatJoints } from './pose'

const MODEL_PATH = '/models/pose_landmarker_lite.task'
const FRAME_INTERVAL_MS = 1000 / 15
// Mất dấu ngắn hơn mức này thì giữ nguyên trạng thái, để dòng chữ không nhấp nháy.
const HOLD_MS = 500

export type PoseState = 'loading' | 'no_person' | 'partial' | 'tracking' | 'failed'

/** Thư viện chỉ được tải khi mở camera. WASM và model lấy từ chính máy chủ web, không qua CDN. */
async function load() {
  const { PoseLandmarker } = await import('@mediapipe/tasks-vision')
  const landmarker = await PoseLandmarker.createFromOptions(
    { wasmLoaderPath, wasmBinaryPath },
    {
      baseOptions: { modelAssetPath: MODEL_PATH, delegate: 'CPU' },
      runningMode: 'VIDEO',
      numPoses: 1,
    },
  )
  return { landmarker, connections: PoseLandmarker.POSE_CONNECTIONS }
}

/** Nhận diện tư thế trên hình camera, vẽ lên lớp phủ và khung xương riêng. Hình không rời khỏi trình duyệt. */
export function usePoseLandmarker(
  videoRef: RefObject<HTMLVideoElement | null>,
  overlayRef: RefObject<HTMLCanvasElement | null>,
  skeletonRef: RefObject<HTMLCanvasElement | null>,
): PoseState {
  const [state, setState] = useState<PoseState>('loading')

  useEffect(() => {
    let cancelled = false
    let frame = 0
    let release = () => {}
    const canvases = () =>
      [overlayRef.current, skeletonRef.current].filter((canvas) => canvas !== null)

    async function run() {
      const { landmarker, connections } = await load()
      if (cancelled) {
        landmarker.close()
        return
      }
      release = () => landmarker.close()
      let lastRun = -Infinity
      let lastSeen = -Infinity

      function detect(now: number) {
        const video = videoRef.current
        const ready = video && video.readyState >= video.HAVE_CURRENT_DATA
        if (!ready || now - lastRun < FRAME_INTERVAL_MS) return
        lastRun = now
        const landmarks: NormalizedLandmark[] | undefined = landmarker.detectForVideo(video, now)
          .landmarks[0]
        for (const canvas of canvases()) {
          // Đặt lại kích thước cũng xóa hình của frame trước.
          canvas.width = video.videoWidth
          canvas.height = video.videoHeight
          if (landmarks) drawPose(canvas, landmarks, connections)
        }
        if (landmarks) {
          lastSeen = now
          setState(hasSquatJoints(landmarks) ? 'tracking' : 'partial')
        } else if (now - lastSeen > HOLD_MS) {
          setState('no_person')
        }
      }

      function loop(now: number) {
        try {
          detect(now)
        } catch (error) {
          fail(error)
          return
        }
        frame = requestAnimationFrame(loop)
      }
      frame = requestAnimationFrame(loop)
    }

    function fail(error: unknown) {
      if (cancelled) return
      console.error('Pose preview stopped', error)
      for (const canvas of canvases()) {
        canvas.getContext('2d')?.clearRect(0, 0, canvas.width, canvas.height)
      }
      setState('failed')
    }

    run().catch(fail)
    return () => {
      cancelled = true
      cancelAnimationFrame(frame)
      release()
    }
  }, [videoRef, overlayRef, skeletonRef])

  return state
}
