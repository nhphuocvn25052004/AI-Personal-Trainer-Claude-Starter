import { render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, expect, test, vi } from 'vitest'

import { CameraPreview } from './CameraPreview'

const { create, detect, close } = vi.hoisted(() => ({
  create: vi.fn(),
  detect: vi.fn(),
  close: vi.fn(),
}))
vi.mock('@mediapipe/tasks-vision', () => ({
  PoseLandmarker: { createFromOptions: create, POSE_CONNECTIONS: [{ start: 11, end: 23 }] },
}))

const stream = {} as MediaStream
const context = {
  beginPath: vi.fn(),
  moveTo: vi.fn(),
  lineTo: vi.fn(),
  stroke: vi.fn(),
  arc: vi.fn(),
  fill: vi.fn(),
  clearRect: vi.fn(),
}
const person = (visibility: (id: number) => number) => ({
  landmarks: [
    Array.from({ length: 33 }, (_, id) => ({ x: 0.5, y: 0.5, z: 0, visibility: visibility(id) })),
  ],
})

beforeEach(() => {
  vi.clearAllMocks()
  create.mockResolvedValue({ detectForVideo: detect, close })
  detect.mockReturnValue({ landmarks: [] })
  vi.spyOn(HTMLMediaElement.prototype, 'readyState', 'get').mockReturnValue(4)
  vi.spyOn(HTMLCanvasElement.prototype, 'getContext').mockReturnValue(context as never)
})
afterEach(() => vi.restoreAllMocks())

test('thấy đủ khớp thì vẽ khung xương và báo đã thấy người', async () => {
  detect.mockReturnValue(person(() => 0.9))
  render(<CameraPreview stream={stream} />)
  expect(await screen.findByText('Đã thấy người.')).toBeInTheDocument()
  expect(context.stroke).toHaveBeenCalled()
  expect(context.arc).toHaveBeenCalled()
})

test('khung xương riêng được vẽ giống lớp phủ trên camera', async () => {
  detect.mockReturnValue(person(() => 0.9))
  render(<CameraPreview stream={stream} />)
  await screen.findByText('Đã thấy người.')
  const skeleton = screen.getByRole('img', { name: /Khung xương mô phỏng/ })
  const drawnOn = vi.mocked(HTMLCanvasElement.prototype.getContext).mock.contexts
  expect(drawnOn).toContain(skeleton)
  expect(new Set(drawnOn).size).toBe(2)
})

test('không có người thì không vẽ gì', async () => {
  render(<CameraPreview stream={stream} />)
  expect(await screen.findByText(/Chưa thấy người/)).toBeInTheDocument()
  expect(context.arc).not.toHaveBeenCalled()
})

test('chân bị khuất thì nhắc lùi xa và không vẽ các điểm đó', async () => {
  detect.mockReturnValue(person((id) => (id < 23 ? 0.9 : 0.2)))
  render(<CameraPreview stream={stream} />)
  expect(await screen.findByText(/Hãy lùi xa camera/)).toBeInTheDocument()
  expect(context.stroke).not.toHaveBeenCalled()
  expect(context.arc.mock.calls.length % 23).toBe(0)
})

test('không tải được model thì chỉ mất khung xương', async () => {
  vi.spyOn(console, 'error').mockImplementation(() => {})
  create.mockRejectedValue(new Error('404'))
  render(<CameraPreview stream={stream} />)
  expect(await screen.findByText(/Bạn vẫn quay và phân tích được/)).toBeInTheDocument()
  expect(screen.getByLabelText('Hình ảnh từ camera')).toBeInTheDocument()
})

test('lỗi khi đang nhận diện thì dừng, không lặp lại mãi', async () => {
  vi.spyOn(console, 'error').mockImplementation(() => {})
  detect.mockImplementation(() => {
    throw new Error('wasm')
  })
  render(<CameraPreview stream={stream} />)
  await screen.findByText(/Không hiển thị được khung xương/)
  await new Promise((resolve) => setTimeout(resolve, 150))
  expect(detect).toHaveBeenCalledTimes(1)
})

test('tắt camera thì giải phóng model', async () => {
  const view = render(<CameraPreview stream={stream} />)
  await screen.findByText(/Chưa thấy người/)
  view.unmount()
  expect(close).toHaveBeenCalledTimes(1)
})

test('tắt camera khi model đang tải thì vẫn giải phóng và không nhận diện', async () => {
  let finish: (value: unknown) => void = () => {}
  create.mockReturnValue(new Promise((resolve) => (finish = resolve)))
  const view = render(<CameraPreview stream={stream} />)
  await waitFor(() => expect(create).toHaveBeenCalled())
  view.unmount()
  finish({ detectForVideo: detect, close })
  await waitFor(() => expect(close).toHaveBeenCalledTimes(1))
  expect(detect).not.toHaveBeenCalled()
})
