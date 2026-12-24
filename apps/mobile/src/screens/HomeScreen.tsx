import { useMutation } from '@tanstack/react-query';
import { router } from 'expo-router';

import { logout } from '../auth';
import { formatDateTime, formatNumber } from '../messages';
import { useCurrentSession, useMe, useProgress, useStartSession } from '../queries';
import { Body, Button, Card, ErrorText, Heading, QueryView, Screen, Stats } from '../ui';

export function HomeScreen() {
  const me = useMe();
  const current = useCurrentSession();
  const progress = useProgress(1);
  const start = useStartSession();
  const signOut = useMutation({ mutationFn: logout });

  return (
    <Screen>
      <Heading>{me.data ? `Chào ${me.data.display_name}` : 'Tổng quan'}</Heading>
      <Card>
        <Heading>Buổi tập</Heading>
        <QueryView query={current}>
          {(session) =>
            session ? (
              <>
                <Body>
                  Đang tập từ {formatDateTime(session.started_at)}, đã ghi {session.set_count} hiệp.
                </Body>
                <Button
                  kind="primary"
                  title="Tiếp tục buổi tập"
                  onPress={() => router.push(`/sessions/${session.id}`)}
                />
              </>
            ) : (
              <>
                <Body>Bạn chưa có buổi tập nào đang diễn ra.</Body>
                <Button
                  kind="primary"
                  title="Bắt đầu buổi tập"
                  disabled={start.isPending}
                  onPress={() => start.mutate()}
                />
              </>
            )
          }
        </QueryView>
        <ErrorText error={start.error} />
      </Card>
      <Card>
        <Heading>Tuần này</Heading>
        <QueryView query={progress}>
          {({ items: [week] }) => (
            <Stats
              items={[
                ['Buổi hoàn thành', week.sessions],
                ['Hiệp', week.sets],
                ['Số lần lặp', formatNumber(week.reps)],
              ]}
            />
          )}
        </QueryView>
      </Card>
      <Button title="Phân tích squat" onPress={() => router.push('/train')} />
      <Button title="Bài tập" onPress={() => router.push('/exercises')} />
      <Button title="Lịch sử" onPress={() => router.push('/history')} />
      <Button title="Tiến độ" onPress={() => router.push('/progress')} />
      <Button title="Hồ sơ" onPress={() => router.push('/profile')} />
      <Button title="Đăng xuất" disabled={signOut.isPending} onPress={() => signOut.mutate()} />
      <ErrorText error={signOut.error} />
    </Screen>
  );
}
