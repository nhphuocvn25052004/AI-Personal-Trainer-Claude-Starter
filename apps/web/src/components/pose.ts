import type { NormalizedLandmark } from '@mediapipe/tasks-vision'

type Point = Pick<NormalizedLandmark, 'x' | 'y' | 'visibility'>

// Cùng ngưỡng và cùng khớp với services/ai-python/app/pipeline/squat.py.
const MIN_VISIBILITY = 0.5
const SQUAT_JOINTS = [
  [11, 23, 25, 27],
  [12, 24, 26, 28],
]

const visible = (point: Point | undefined) =>
  point !== undefined && point.visibility >= MIN_VISIBILITY

/** Có thấy rõ vai, hông, gối và cổ chân của ít nhất một bên hay không. */
export const hasSquatJoints = (points: Point[]) =>
  SQUAT_JOINTS.some((side) => side.every((id) => visible(points[id])))

/** Vẽ khung xương; bỏ qua các điểm có độ tin cậy thấp thay vì vẽ vị trí đoán. */
export function drawPose(
  canvas: HTMLCanvasElement,
  points: Point[],
  connections: { start: number; end: number }[],
) {
  const context = canvas.getContext('2d')
  if (!context) return
  const { width, height } = canvas
  const unit = Math.max(width, height) / 320
  context.lineWidth = unit
  context.lineCap = 'round'
  context.strokeStyle = '#ffffff'
  context.fillStyle = '#22c55e'
  for (const { start, end } of connections) {
    if (!visible(points[start]) || !visible(points[end])) continue
    context.beginPath()
    context.moveTo(points[start].x * width, points[start].y * height)
    context.lineTo(points[end].x * width, points[end].y * height)
    context.stroke()
  }
  for (const point of points) {
    if (!visible(point)) continue
    context.beginPath()
    context.arc(point.x * width, point.y * height, unit * 1.3, 0, 2 * Math.PI)
    context.fill()
  }
}
