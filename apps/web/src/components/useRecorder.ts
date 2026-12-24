import { useCallback, useEffect, useRef, useState } from 'react'

export const COUNTDOWN_S = 5
export const MAX_RECORDING_S = 60
const FORMATS = ['video/webm;codecs=vp8', 'video/webm', 'video/mp4']

export type RecorderState =
  'idle' | 'opening' | 'denied' | 'unavailable' | 'ready' | 'countdown' | 'recording'

/** Camera và ghi hình. Không ghi âm. Camera luôn được tắt khi rời trang hoặc quay xong. */
export function useRecorder(onRecorded: (video: File) => void) {
  const [state, setState] = useState<RecorderState>('idle')
  const [seconds, setSeconds] = useState(0)
  const [stream, setStream] = useState<MediaStream | null>(null)
  const recorder = useRef<MediaRecorder | null>(null)
  const timer = useRef<ReturnType<typeof setInterval>>(undefined)
  const mounted = useRef(true)

  const close = useCallback(() => {
    clearInterval(timer.current)
    setStream((active) => {
      active?.getTracks().forEach((track) => track.stop())
      return null
    })
  }, [])

  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
      clearInterval(timer.current)
    }
  }, [])
  // Dọn stream khi component bị gỡ hoặc khi mở stream khác.
  useEffect(() => () => stream?.getTracks().forEach((track) => track.stop()), [stream])

  async function open() {
    if (!('mediaDevices' in navigator) || typeof MediaRecorder === 'undefined') {
      setState('unavailable')
      return
    }
    setState('opening')
    try {
      const opened = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 1280 }, height: { ideal: 720 } },
        audio: false,
      })
      if (!mounted.current) {
        opened.getTracks().forEach((track) => track.stop())
        return
      }
      // Người dùng rút camera hoặc thu hồi quyền giữa chừng.
      opened.getVideoTracks()[0].addEventListener('ended', () => {
        close()
        setState('unavailable')
      })
      setStream(opened)
      setState('ready')
    } catch (error) {
      const denied = error instanceof DOMException && error.name === 'NotAllowedError'
      setState(denied ? 'denied' : 'unavailable')
    }
  }

  function countTo(limit: number, done: () => void) {
    clearInterval(timer.current)
    let elapsed = 0
    setSeconds(0)
    timer.current = setInterval(() => {
      elapsed += 1
      setSeconds(elapsed)
      if (elapsed >= limit) {
        clearInterval(timer.current)
        done()
      }
    }, 1000)
  }

  function start() {
    setState('countdown')
    countTo(COUNTDOWN_S, record)
  }

  function record() {
    if (!stream) return
    const mimeType = FORMATS.find((format) => MediaRecorder.isTypeSupported(format))
    const active = new MediaRecorder(stream, { mimeType, videoBitsPerSecond: 2_500_000 })
    const chunks: Blob[] = []
    active.ondataavailable = (event) => chunks.push(event.data)
    active.onstop = () => {
      close()
      if (!mounted.current) return
      setState('idle')
      onRecorded(new File(chunks, 'recording', { type: active.mimeType }))
    }
    recorder.current = active
    active.start()
    setState('recording')
    countTo(MAX_RECORDING_S - 1, stop)
  }

  function stop() {
    clearInterval(timer.current)
    if (recorder.current?.state === 'recording') recorder.current.stop()
  }

  function cancel() {
    close()
    setState('idle')
  }

  return { state, seconds, stream, open, start, stop, cancel }
}
