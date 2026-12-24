import { act, fireEvent, screen, waitFor } from '@testing-library/react-native';
import { File } from 'expo-file-system';
import * as SecureStore from 'expo-secure-store';
import { renderRouter } from 'expo-router/testing-library';
import { AppState, type AppStateStatus } from 'react-native';

import type { Schemas } from './api/client';
import { useAuth } from './auth';

jest.mock('expo-secure-store', () => {
  const values = new Map<string, string>();
  return {
    getItemAsync: async (key: string) => values.get(key) ?? null,
    setItemAsync: async (key: string, value: string) => void values.set(key, value),
    deleteItemAsync: async (key: string) => void values.delete(key),
  };
});
jest.mock('expo-keep-awake', () => ({ useKeepAwake: () => {} }));

const mockCamera = {
  permission: { granted: true, canAskAgain: true },
  request: jest.fn(),
  refresh: jest.fn(),
  recordAsync: jest.fn(),
  stopRecording: jest.fn(),
};
jest.mock('expo-camera', () => {
  const { useEffect, useImperativeHandle } = jest.requireActual('react');
  return {
    useCameraPermissions: () => [mockCamera.permission, mockCamera.request, mockCamera.refresh],
    CameraView: function CameraView({
      ref,
      onCameraReady,
    }: {
      ref: unknown;
      onCameraReady: () => void;
    }) {
      useImperativeHandle(ref, () => mockCamera);
      useEffect(onCameraReady, []);
      return null;
    },
  };
});

type Reply = { status?: number; body?: unknown };
type Handler = (body: unknown, request: Request) => Reply;
const originalFetch = globalThis.fetch;
let calls: string[];

function mockApi(routes: Record<string, Handler>) {
  calls = [];
  globalThis.fetch = (async (input: Request | string, init?: RequestInit) => {
    const request = new Request(input, init);
    const key = `${request.method} ${new URL(request.url).pathname}`;
    calls.push(key);
    const handler = routes[key];
    if (!handler) throw new Error(`Unexpected request: ${key}`);
    const text = await request.text();
    const { status = 200, body } = handler(text ? JSON.parse(text) : undefined, request);
    return new Response(status === 204 ? null : JSON.stringify(body), { status });
  }) as typeof fetch;
}

const failure = (status: number, code: string): Reply => ({
  status,
  body: { error: { code, message: 'x', request_id: 'x' } },
});
const tokens = (n: number) => ({
  body: { access_token: `access-${n}`, refresh_token: `refresh-${n}`, expires_in: 900 },
});
const page =
  (items: unknown[], next_cursor: string | null = null) =>
  () => ({
    body: { items, next_cursor },
  });
const me = { id: 'u', email: 'a@example.com', display_name: 'An', height_cm: 170, goal: null };
const week = { week_start: '2026-12-21', sessions: 2, sets: 3, reps: 45, volume_kg: 0 };
const home: Record<string, Handler> = {
  'GET /v1/me': () => ({ body: { ...me, weight_kg: null } }),
  'GET /v1/sessions': page([]),
  'GET /v1/progress': page([week]),
};
const signedIn: Record<string, Handler> = {
  ...home,
  'POST /v1/auth/refresh': () => tokens(1),
};

const analysis = (result: Partial<Schemas['Analysis']['result']>) => ({
  id: 'a1',
  exercise_id: 'e1',
  exercise_slug: 'squat',
  exercise_name: 'Squat',
  status: result.reason ? 'insufficient_data' : 'completed',
  created_at: '2026-12-24T01:00:00Z',
  session_id: null,
  result: {
    reason: null,
    rep_count: 1,
    reps: [],
    summary: null,
    observations: [{ code: 'depth_above_parallel', rep_indexes: [1] }],
    not_assessed: ['knee_valgus'],
    ...result,
  },
});

async function open(url: string) {
  await SecureStore.setItemAsync('refresh_token', 'refresh-0');
  await renderRouter('./app', { initialUrl: url });
}
const press = async (name: string) => fireEvent.press(await screen.findByRole('button', { name }));

let appStateListeners: ((state: AppStateStatus) => void)[];
beforeEach(async () => {
  await SecureStore.deleteItemAsync('refresh_token');
  useAuth.setState({ status: 'loading' });
  mockCamera.permission = { granted: true, canAskAgain: true };
  mockCamera.recordAsync.mockReset();
  mockCamera.stopRecording.mockReset();
  appStateListeners = [];
  jest.spyOn(AppState, 'addEventListener').mockImplementation((_, listener) => {
    appStateListeners.push(listener);
    return { remove: () => void appStateListeners.splice(appStateListeners.indexOf(listener), 1) };
  });
});
afterEach(() => {
  globalThis.fetch = originalFetch;
  jest.restoreAllMocks();
});

test('khách đăng nhập, refresh token được lưu trong kho khóa', async () => {
  let sent: unknown;
  mockApi({
    ...home,
    'POST /v1/auth/login': (body) => {
      sent = body;
      return tokens(1);
    },
  });
  await renderRouter('./app', { initialUrl: '/' });
  await fireEvent.changeText(await screen.findByLabelText('Email'), 'a@example.com');
  await fireEvent.changeText(screen.getByLabelText('Mật khẩu'), 'secret-pass');
  await press('Đăng nhập');
  expect(await screen.findByText('Chào An')).toBeOnTheScreen();
  expect(sent).toEqual({ email: 'a@example.com', password: 'secret-pass', client: 'mobile' });
  expect(await SecureStore.getItemAsync('refresh_token')).toBe('refresh-1');
});

test('đăng ký thiếu dữ liệu thì báo lỗi, không gọi API', async () => {
  mockApi({});
  await renderRouter('./app', { initialUrl: '/register' });
  await fireEvent.changeText(await screen.findByLabelText('Mật khẩu'), 'short');
  await press('Tạo tài khoản');
  expect(await screen.findByText('Mật khẩu cần ít nhất 10 ký tự.')).toBeOnTheScreen();
  expect(screen.getByText('Email không hợp lệ.')).toBeOnTheScreen();
  expect(calls).toEqual([]);
});

test('mất mạng khi mở ứng dụng không làm mất phiên', async () => {
  mockApi({});
  await open('/');
  expect(await screen.findByText(/Không kết nối được tới máy chủ/)).toBeOnTheScreen();
  expect(await SecureStore.getItemAsync('refresh_token')).toBe('refresh-0');
  mockApi(signedIn);
  await press('Thử lại');
  expect(await screen.findByText('Chào An')).toBeOnTheScreen();
});

test('access token hết hạn: làm mới một lần cho nhiều request rồi gửi lại', async () => {
  let refreshes = 0;
  const guarded =
    (handler: Handler): Handler =>
    (body, request) =>
      request.headers.get('Authorization') === 'Bearer access-2'
        ? handler(body, request)
        : failure(401, 'unauthorized');
  mockApi({
    ...Object.fromEntries(Object.entries(home).map(([key, h]) => [key, guarded(h)])),
    'POST /v1/auth/refresh': (body) => {
      refreshes += 1;
      expect(body).toEqual({ refresh_token: `refresh-${refreshes - 1}` });
      return tokens(refreshes);
    },
  });
  await open('/');
  expect(await screen.findByText('Chào An')).toBeOnTheScreen();
  expect(refreshes).toBe(2);
});

test('phiên bị thu hồi thì quay về màn hình đăng nhập và xóa token', async () => {
  mockApi({ 'POST /v1/auth/refresh': () => failure(401, 'unauthorized') });
  await open('/profile');
  expect(await screen.findByLabelText('Mật khẩu')).toBeOnTheScreen();
  expect(await SecureStore.getItemAsync('refresh_token')).toBeNull();
});

test('từ chối vĩnh viễn quyền camera: hướng dẫn mở Cài đặt', async () => {
  mockCamera.permission = { granted: false, canAskAgain: false };
  mockApi(signedIn);
  await open('/train');
  await press('Quay video');
  expect(await screen.findByRole('button', { name: 'Mở Cài đặt' })).toBeOnTheScreen();
  expect(screen.queryByRole('button', { name: 'Bắt đầu quay' })).toBeNull();
});

async function startRecording() {
  await press('Quay video');
  await press('Bắt đầu quay');
  await act(async () => jest.advanceTimersByTime(10_000));
  await waitFor(() => expect(mockCamera.recordAsync).toHaveBeenCalled());
}

function recordedFile() {
  const file = new File('file:///mock/cache/squat.mp4');
  file.create({ overwrite: true, intermediates: true });
  file.write('video');
  return file;
}

test('quay, đồng ý, tải lên qua token mới, xem kết quả rồi xóa bản tạm', async () => {
  const file = recordedFile();
  mockCamera.recordAsync.mockResolvedValue({ uri: file.uri });
  const upload = jest
    .spyOn(File.prototype, 'upload')
    .mockResolvedValueOnce({
      status: 401,
      headers: {},
      body: JSON.stringify(failure(401, 'unauthorized').body),
    })
    .mockResolvedValueOnce({ status: 201, headers: {}, body: JSON.stringify(analysis({})) });
  let refreshes = 0;
  mockApi({ ...signedIn, 'POST /v1/auth/refresh': () => tokens(++refreshes) });
  await open('/train');
  await startRecording();

  expect(await screen.findByRole('button', { name: 'Phân tích' })).toBeDisabled();
  await fireEvent(screen.getByRole('switch'), 'valueChange', true);
  await press('Phân tích');
  expect(await screen.findByText('Hông chưa xuống ngang gối: lần 1')).toBeOnTheScreen();
  expect(upload).toHaveBeenLastCalledWith(
    'http://api.test/v1/analyses',
    expect.objectContaining({
      fieldName: 'video',
      headers: { Authorization: 'Bearer access-2' },
      parameters: { exercise: 'squat', consent: 'true' },
    }),
  );
  await waitFor(() => expect(file.exists).toBe(false));
});

test('mất mạng khi tải lên: giữ video để thử lại', async () => {
  const file = recordedFile();
  mockCamera.recordAsync.mockResolvedValue({ uri: file.uri });
  jest.spyOn(File.prototype, 'upload').mockRejectedValue(new Error('offline'));
  mockApi(signedIn);
  await open('/train');
  await startRecording();
  await fireEvent(await screen.findByRole('switch'), 'valueChange', true);
  await press('Phân tích');
  expect(await screen.findByText(/Không kết nối được tới máy chủ/)).toBeOnTheScreen();
  expect(screen.getByRole('button', { name: 'Thử lại' })).toBeEnabled();
  expect(file.exists).toBe(true);
});

test('ứng dụng xuống nền khi đang quay: dừng và bỏ đoạn video dở', async () => {
  const file = recordedFile();
  let finish = (_: { uri: string }) => {};
  mockCamera.recordAsync.mockReturnValue(new Promise((resolve) => (finish = resolve)));
  mockCamera.stopRecording.mockImplementation(() => finish({ uri: file.uri }));
  mockApi(signedIn);
  await open('/train');
  await startRecording();
  await act(async () => [...appStateListeners].forEach((listener) => listener('background')));
  expect(await screen.findByText(/Quay bị gián đoạn/)).toBeOnTheScreen();
  expect(file.exists).toBe(false);
  expect(screen.queryByText('Video đã sẵn sàng')).toBeNull();
});

test('không đủ dữ liệu: không hiển thị nhận xét hay nút lưu', async () => {
  mockApi({
    ...signedIn,
    'GET /v1/analyses/a2': () => ({
      body: analysis({ reason: 'side_view_required', rep_count: 0, observations: [] }),
    }),
  });
  await open('/analyses/a2');
  expect(await screen.findByText(/Cần quay nghiêng/)).toBeOnTheScreen();
  expect(screen.queryByText('Nhận xét')).toBeNull();
  expect(screen.queryByText('Lưu vào buổi tập')).toBeNull();
});

test('ghi hiệp vào buổi tập, chấp nhận dấu phẩy thập phân', async () => {
  const session = { id: 's1', status: 'in_progress', started_at: '2026-12-24T01:00:00Z' };
  const set = { id: 'x', exercise_name: 'Squat', set_number: 1, reps: 8, weight_kg: 42.5 };
  let sent: unknown;
  mockApi({
    ...signedIn,
    'GET /v1/sessions/s1': () => ({ body: { ...session, sets: sent ? [set] : [] } }),
    'GET /v1/exercises': page([{ id: 'e1', name: 'Squat' }]),
    'POST /v1/sessions/s1/sets': (body) => {
      sent = body;
      return { status: 201, body: { ...session, sets: [set] } };
    },
  });
  await open('/sessions/s1');
  await fireEvent.changeText(await screen.findByLabelText('Số lần lặp'), '8');
  await fireEvent.changeText(screen.getByLabelText('Mức tạ (kg, tùy chọn)'), '42,5');
  await press('Lưu hiệp');
  expect(await screen.findByText('Squat, hiệp 1: 8 lần × 42,5 kg')).toBeOnTheScreen();
  expect(sent).toEqual({ exercise_id: 'e1', reps: 8, weight_kg: 42.5 });
});

test('tiến độ đổi được chỉ số', async () => {
  mockApi(signedIn);
  await open('/progress');
  expect(await screen.findByLabelText('Tuần 21/12: 45 lần')).toBeOnTheScreen();
  await fireEvent.press(screen.getByRole('radio', { name: 'Buổi tập' }));
  expect(await screen.findByLabelText('Tuần 21/12: 2 buổi')).toBeOnTheScreen();
});

test('hồ sơ: kiểm tra giới hạn; xóa tài khoản sai mật khẩu không làm mất phiên', async () => {
  mockApi({
    ...signedIn,
    'POST /v1/me/deletion': (body) =>
      (body as { password: string }).password === 'right'
        ? { status: 204 }
        : failure(401, 'invalid_credentials'),
  });
  await open('/profile');
  await fireEvent.changeText(await screen.findByLabelText('Chiều cao (cm)'), '20');
  await press('Lưu hồ sơ');
  expect(await screen.findByText('Nhập từ 50 đến 272.')).toBeOnTheScreen();

  await press('Xóa tài khoản');
  const password = await screen.findByLabelText('Nhập mật khẩu để xác nhận');
  await fireEvent.changeText(password, 'wrong');
  await press('Xóa vĩnh viễn tài khoản');
  expect(await screen.findByText('Email hoặc mật khẩu không đúng.')).toBeOnTheScreen();
  await fireEvent.changeText(password, 'right');
  await press('Xóa vĩnh viễn tài khoản');
  await waitFor(() => expect(useAuth.getState().status).toBe('guest'));
  expect(await SecureStore.getItemAsync('refresh_token')).toBeNull();
});
