import { screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { expect, test, vi } from 'vitest'

import type { Schemas } from '../api/client'
import { failure, mockApi, renderApp } from '../test/render'

// Khung xương có test riêng; ở đây chỉ cần camera hoạt động khi không có model.
vi.mock('../components/usePoseLandmarker', () => ({ usePoseLandmarker: () => 'failed' }))

const user = userEvent.setup()
const noSessions = () => ({ body: { items: [], next_cursor: null } })

const me = (display_name: string): Schemas['Me'] => ({
  id: 'u',
  display_name,
  height_cm: null,
  weight_kg: null,
  goal: null,
  created_at: '2026-12-24T01:00:00Z',
})

function analysis(result: Partial<Schemas['Analysis']['result']>): Schemas['Analysis'] {
  return {
    id: 'a1',
    exercise_id: 'e1',
    exercise_slug: 'squat',
    exercise_name: 'Squat',
    status: 'completed',
    created_at: '2026-12-24T01:00:00Z',
    session_id: null,
    result: {
      exercise: 'squat',
      status: 'completed',
      reason: null,
      pipeline_version: 't',
      video: { duration_s: 5, frames_analyzed: 75, frames_with_pose: 75 },
      movement: 'squat',
      view: 'side',
      rep_count: 1,
      reps: [
        {
          index: 1,
          start_s: 1,
          bottom_s: 2,
          end_s: 3.5,
          min_knee_angle_deg: 95.4,
          min_hip_angle_deg: 80,
          max_trunk_lean_deg: 30,
          knee_rom_deg: 80,
          end_knee_angle_deg: 175,
          reached_parallel: false,
        },
      ],
      summary: {
        mean_min_knee_angle_deg: 95.4,
        mean_knee_rom_deg: 80,
        mean_max_trunk_lean_deg: 30,
      },
      observations: [{ code: 'depth_above_parallel', rep_indexes: [1] }],
      not_assessed: ['knee_valgus'],
      ...result,
    },
  }
}

test('mở ứng dụng là dùng được ngay, không cần đăng nhập', async () => {
  mockApi({
    'GET /v1/me': () => ({ body: me('Bạn') }),
    'GET /v1/sessions': noSessions,
    'GET /v1/progress': () => ({
      body: { items: [{ sessions: 0, sets: 0, reps: 0 }], next_cursor: null },
    }),
  })
  renderApp('/')
  expect(await screen.findByRole('heading', { name: 'Chào Bạn' })).toBeInTheDocument()
  expect(screen.queryByText(/đăng nhập|đăng xuất/i)).not.toBeInTheDocument()
})

test('xóa toàn bộ dữ liệu cần xác nhận, sau đó hồ sơ về mặc định', async () => {
  let deleted = false
  const calls = mockApi({
    'GET /v1/me': () => ({ body: me(deleted ? 'Bạn' : 'Lan') }),
    'POST /v1/me/deletion': () => {
      deleted = true
      return { status: 204 }
    },
  })
  renderApp('/profile')
  expect(await screen.findByLabelText('Tên hiển thị')).toHaveValue('Lan')
  await user.click(screen.getByText('Xóa toàn bộ dữ liệu'))
  await user.click(screen.getByRole('button', { name: 'Xóa vĩnh viễn' }))
  expect(calls).not.toContain('POST /v1/me/deletion')

  await user.click(screen.getByRole('checkbox'))
  await user.click(screen.getByRole('button', { name: 'Xóa vĩnh viễn' }))
  expect(await screen.findByText('Đã xóa toàn bộ dữ liệu.')).toBeInTheDocument()
  expect(await screen.findByLabelText('Tên hiển thị')).toHaveValue('Bạn')
})

test('chỉ gửi video sau khi người dùng đồng ý', async () => {
  URL.createObjectURL = vi.fn(() => 'blob:x')
  URL.revokeObjectURL = vi.fn()
  // jsdom không đọc lại được thân Request chứa File; việc gửi multipart thật do E2E kiểm tra.
  const set = vi.spyOn(FormData.prototype, 'set')
  mockApi({
    'POST /v1/analyses': () => ({ status: 201, body: analysis({}) }),
    'GET /v1/sessions': noSessions,
  })
  renderApp('/train')
  const file = new File(['video'], 'squat.mp4', { type: 'video/mp4' })
  await user.upload(screen.getByLabelText('Tải video lên'), file)
  const submit = screen.getByRole('button', { name: 'Phân tích' })
  expect(submit).toBeDisabled()
  await user.click(screen.getByRole('checkbox'))
  await user.click(submit)
  expect(await screen.findByRole('heading', { name: 'Kết quả Squat' })).toBeInTheDocument()
  expect(set).toHaveBeenCalledWith('consent', 'true')
  expect(set).toHaveBeenCalledWith('video', file)
})

test('từ chối quyền camera vẫn cho tải video lên', async () => {
  vi.stubGlobal('MediaRecorder', class {})
  Object.defineProperty(navigator, 'mediaDevices', {
    configurable: true,
    value: { getUserMedia: () => Promise.reject(new DOMException('', 'NotAllowedError')) },
  })
  renderApp('/train')
  await user.click(screen.getByRole('button', { name: 'Mở camera' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('chưa được phép dùng camera')
  expect(screen.getByLabelText('Tải video lên')).toBeInTheDocument()
})

test('rời trang khi đang mở camera thì camera bị tắt', async () => {
  const stop = vi.fn()
  const track = { stop, addEventListener: vi.fn() }
  vi.stubGlobal('MediaRecorder', class {})
  Object.defineProperty(navigator, 'mediaDevices', {
    configurable: true,
    value: {
      getUserMedia: async () => ({ getTracks: () => [track], getVideoTracks: () => [track] }),
    },
  })
  const view = renderApp('/train')
  await user.click(screen.getByRole('button', { name: 'Mở camera' }))
  await screen.findByRole('button', { name: 'Bắt đầu quay' })
  view.unmount()
  expect(stop).toHaveBeenCalled()
})

test('kết quả hiển thị nhận xét và lưu được vào buổi tập mới', async () => {
  let saved: unknown
  let sessionId: string | null = null
  mockApi({
    'GET /v1/analyses/a1': () => ({ body: { ...analysis({}), session_id: sessionId } }),
    'GET /v1/sessions': noSessions,
    'POST /v1/sessions': () => ({ status: 201, body: { id: 's1', sets: [] } }),
    'POST /v1/sessions/s1/sets': async (request) => {
      saved = await request.json()
      sessionId = 's1'
      return { status: 201, body: { id: 's1', sets: [] } }
    },
  })
  renderApp('/analyses/a1')
  expect(await screen.findByText('Hông chưa xuống ngang gối: lần 1')).toBeInTheDocument()
  expect(screen.getByText(/không đánh giá gối chụm vào trong/i)).toBeInTheDocument()
  const button = screen.getByRole('button', { name: 'Bắt đầu buổi tập và lưu' })
  await waitFor(() => expect(button).toBeEnabled())
  await user.click(button)
  expect(await screen.findByRole('link', { name: 'buổi tập' })).toHaveAttribute(
    'href',
    '/sessions/s1',
  )
  expect(saved).toEqual({ exercise_id: 'e1', analysis_id: 'a1', reps: 1, weight_kg: null })
})

test('không đủ dữ liệu thì không hiển thị số liệu nào', async () => {
  mockApi({
    'GET /v1/analyses/a1': () => ({
      body: analysis({
        status: 'insufficient_data',
        reason: 'side_view_required',
        rep_count: 0,
        reps: [],
        summary: null,
        observations: [],
      }),
    }),
  })
  renderApp('/analyses/a1')
  expect(await screen.findByText(/Cần quay nghiêng/)).toBeInTheDocument()
  expect(screen.queryByText('Nhận xét')).not.toBeInTheDocument()
  expect(screen.queryByRole('button', { name: /lưu/i })).not.toBeInTheDocument()
})

test('tiến độ: biểu đồ và bảng cùng số liệu, đổi được chỉ số', async () => {
  const week = (week_start: string, reps: number, sessions: number) => ({
    week_start,
    reps,
    sessions,
    sets: 1,
    volume_kg: 0,
  })
  mockApi({
    'GET /v1/progress': () => ({
      body: { items: [week('2026-12-14', 30, 1), week('2026-12-21', 45, 2)], next_cursor: null },
    }),
  })
  renderApp('/progress')
  const chart = await screen.findByRole('group', { name: /theo tuần/ })
  expect(within(chart).getByRole('img', { name: 'Tuần 21/12: 45 lần' })).toBeInTheDocument()
  await user.selectOptions(screen.getByLabelText('Chỉ số'), 'sessions')
  expect(screen.getByRole('img', { name: 'Tuần 21/12: 2 buổi' })).toBeInTheDocument()
  expect(screen.getByRole('cell', { name: '45' })).toBeInTheDocument()
})

test('lịch sử tải thêm trang tiếp theo', async () => {
  const session = (id: string, set_count: number) => ({
    id,
    set_count,
    status: 'completed',
    started_at: '2026-12-24T01:00:00Z',
    total_reps: 0,
  })
  mockApi({
    'GET /v1/sessions': (request) =>
      new URL(request.url).searchParams.get('cursor') === 's1'
        ? { body: { items: [session('s2', 7)], next_cursor: null } }
        : { body: { items: [session('s1', 3)], next_cursor: 's1' } },
    'GET /v1/analyses': () => failure(503, 'ai_unavailable'),
  })
  renderApp('/history')
  await user.click(await screen.findByRole('button', { name: 'Xem thêm' }))
  expect(await screen.findByText(/7 hiệp/)).toBeInTheDocument()
  expect(screen.getByText(/3 hiệp/)).toBeInTheDocument()
  expect(screen.queryByRole('button', { name: 'Xem thêm' })).not.toBeInTheDocument()
  expect(screen.getByRole('button', { name: 'Thử lại' })).toBeInTheDocument()
})
