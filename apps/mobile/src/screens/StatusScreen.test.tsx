import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { render, screen } from '@testing-library/react-native';

import { StatusScreen } from './StatusScreen';

const originalFetch = globalThis.fetch;
const originalUrl = process.env.EXPO_PUBLIC_API_URL;

function mockFetch(status: number, body: unknown) {
  const mock = jest.fn(async () => ({
    ok: status < 400,
    status,
    json: async () => body,
  }));
  globalThis.fetch = mock as unknown as typeof fetch;
  return mock;
}

async function renderScreen() {
  const client = new QueryClient({ defaultOptions: { queries: { gcTime: Infinity } } });
  await render(
    <QueryClientProvider client={client}>
      <StatusScreen />
    </QueryClientProvider>,
  );
}

beforeEach(() => {
  process.env.EXPO_PUBLIC_API_URL = 'http://api.test';
});

afterEach(() => {
  globalThis.fetch = originalFetch;
  process.env.EXPO_PUBLIC_API_URL = originalUrl;
});

test('hiển thị khi mọi dịch vụ sẵn sàng', async () => {
  const fetchMock = mockFetch(200, { status: 'ok', checks: { database: 'ok', ai: 'ok' } });
  await renderScreen();
  expect(await screen.findByText('Tất cả dịch vụ đã sẵn sàng.')).toBeTruthy();
  expect(fetchMock).toHaveBeenCalledWith('http://api.test/readyz', expect.anything());
});

test('hiển thị dịch vụ chưa sẵn sàng khi API trả 503', async () => {
  mockFetch(503, { status: 'unavailable', checks: { ai: 'unavailable' } });
  await renderScreen();
  expect(await screen.findByText('ai: unavailable')).toBeTruthy();
});

test('báo lỗi khi API trả lỗi', async () => {
  mockFetch(500, {});
  await renderScreen();
  expect(await screen.findByText('Không kết nối được tới API.')).toBeTruthy();
});

test('không gọi mạng khi chưa cấu hình địa chỉ API', async () => {
  process.env.EXPO_PUBLIC_API_URL = '';
  const fetchMock = mockFetch(200, {});
  await renderScreen();
  expect(await screen.findByText('Không kết nối được tới API.')).toBeTruthy();
  expect(fetchMock).not.toHaveBeenCalled();
});
