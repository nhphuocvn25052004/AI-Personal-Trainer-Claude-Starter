import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { Stack } from 'expo-router';
import { useEffect } from 'react';

import { restoreSession, useAuth } from '../src/auth';
import { Button, ErrorText, Loading, Screen } from '../src/ui';

// Expo Router dùng export này để hiển thị màn hình lỗi thay vì làm ứng dụng thoát.
export { ErrorBoundary } from 'expo-router';

const queryClient = new QueryClient();

export default function RootLayout() {
  const status = useAuth((s) => s.status);

  useEffect(() => {
    void restoreSession();
  }, []);
  // Dữ liệu của người vừa đăng xuất không được hiện cho người đăng nhập sau.
  useEffect(() => {
    if (status === 'guest') queryClient.clear();
  }, [status]);

  if (status === 'loading') {
    return (
      <Screen>
        <Loading />
      </Screen>
    );
  }
  if (status === 'error') {
    return (
      <Screen>
        <ErrorText error="Không kết nối được tới máy chủ. Hãy kiểm tra mạng rồi thử lại." />
        <Button title="Thử lại" onPress={() => void restoreSession()} />
      </Screen>
    );
  }
  const signedIn = status === 'user';
  return (
    <QueryClientProvider client={queryClient}>
      <Stack>
        <Stack.Protected guard={signedIn} redirectTo="login">
          <Stack.Screen name="index" options={{ title: 'AI Personal Trainer' }} />
          <Stack.Screen name="exercises/index" options={{ title: 'Bài tập' }} />
          <Stack.Screen name="exercises/[slug]" options={{ title: 'Bài tập' }} />
          <Stack.Screen name="train" options={{ title: 'Phân tích squat' }} />
          <Stack.Screen name="analyses/[id]" options={{ title: 'Kết quả' }} />
          <Stack.Screen name="sessions/[id]" options={{ title: 'Buổi tập' }} />
          <Stack.Screen name="history" options={{ title: 'Lịch sử' }} />
          <Stack.Screen name="progress" options={{ title: 'Tiến độ' }} />
          <Stack.Screen name="profile" options={{ title: 'Hồ sơ' }} />
        </Stack.Protected>
        <Stack.Protected guard={!signedIn} redirectTo="index">
          <Stack.Screen name="login" options={{ title: 'Đăng nhập' }} />
          <Stack.Screen name="register" options={{ title: 'Tạo tài khoản' }} />
        </Stack.Protected>
        <Stack.Screen name="status" options={{ title: 'Trạng thái hệ thống' }} />
      </Stack>
    </QueryClientProvider>
  );
}
