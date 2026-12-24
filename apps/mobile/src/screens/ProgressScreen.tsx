import { useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

import { formatNumber, formatWeek } from '../messages';
import { useProgress } from '../queries';
import { Body, Card, Choice, Heading, QueryView, Screen, colors } from '../ui';

const metrics = [
  { value: 'reps', label: 'Số lần lặp', unit: 'lần' },
  { value: 'sessions', label: 'Buổi tập', unit: 'buổi' },
  { value: 'volume_kg', label: 'Khối lượng', unit: 'kg' },
] as const;
type Metric = (typeof metrics)[number]['value'];

const ranges = [
  { value: 8, label: '8 tuần' },
  { value: 26, label: '26 tuần' },
];

export function ProgressScreen() {
  const [weeks, setWeeks] = useState(8);
  const [metric, setMetric] = useState<Metric>('reps');
  const { label, unit } = metrics.find((m) => m.value === metric) ?? metrics[0];
  return (
    <Screen>
      <Choice label="Chỉ số" value={metric} options={metrics} onChange={setMetric} />
      <Choice label="Khoảng thời gian" value={weeks} options={ranges} onChange={setWeeks} />
      <QueryView query={useProgress(weeks)}>
        {({ items }) => {
          if (items.every((w) => w.sessions === 0)) {
            return <Body>Chưa có buổi tập nào hoàn thành trong khoảng thời gian này.</Body>;
          }
          const max = Math.max(1, ...items.map((w) => w[metric]));
          return (
            <Card>
              <Heading>{label} mỗi tuần</Heading>
              {items.map((w) => (
                <View
                  key={w.week_start}
                  accessible
                  accessibilityLabel={`Tuần ${formatWeek(w.week_start)}: ${formatNumber(w[metric])} ${unit}`}
                  style={styles.row}
                >
                  <Text style={styles.week}>{formatWeek(w.week_start)}</Text>
                  <View style={styles.track}>
                    <View style={[styles.bar, { width: `${(w[metric] / max) * 100}%` }]} />
                  </View>
                  <Text style={styles.value}>{formatNumber(w[metric])}</Text>
                </View>
              ))}
              <Body muted>Chỉ tính các buổi tập đã hoàn thành.</Body>
            </Card>
          );
        }}
      </QueryView>
    </Screen>
  );
}

const styles = StyleSheet.create({
  row: { flexDirection: 'row', alignItems: 'center', gap: 8, minHeight: 24 },
  week: { width: 48, color: colors.muted },
  track: { flex: 1 },
  bar: {
    height: 16,
    borderTopRightRadius: 4,
    borderBottomRightRadius: 4,
    backgroundColor: '#257de0',
  },
  value: { minWidth: 48, textAlign: 'right', color: colors.text },
});
