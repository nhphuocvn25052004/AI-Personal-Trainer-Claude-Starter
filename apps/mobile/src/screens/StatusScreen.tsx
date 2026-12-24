import { useQuery } from '@tanstack/react-query';
import { StyleSheet, Text, View } from 'react-native';

import { fetchReadiness } from '../readiness';

export function StatusScreen() {
  const { data, isPending, isError } = useQuery({
    queryKey: ['readiness'],
    queryFn: ({ signal }) => fetchReadiness(signal),
    retry: false,
  });

  return (
    <View style={styles.container}>
      {isPending && <Text>Đang kiểm tra dịch vụ…</Text>}
      {isError && <Text accessibilityRole="alert">Không kết nối được tới API.</Text>}
      {data && (
        <>
          <Text>
            {data.status === 'ok' ? 'Tất cả dịch vụ đã sẵn sàng.' : 'Một số dịch vụ chưa sẵn sàng.'}
          </Text>
          {Object.entries(data.checks).map(([name, status]) => (
            <Text key={name}>{`${name}: ${status}`}</Text>
          ))}
        </>
      )}
    </View>
  );
}

const styles = StyleSheet.create({
  container: { flex: 1, alignItems: 'center', justifyContent: 'center', gap: 8 },
});
