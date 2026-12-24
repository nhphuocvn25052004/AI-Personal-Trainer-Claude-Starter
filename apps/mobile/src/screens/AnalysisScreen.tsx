import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useState } from 'react';

import { api, unwrap, type Schemas } from '../api/client';
import { formatDateTime, formatNumber, notAssessed, observations, reasons } from '../messages';
import { parseSet } from '../parseSet';
import { useCurrentSession } from '../queries';
import { Body, Button, Card, ErrorText, Field, Heading, QueryView, Screen, Stats } from '../ui';

const degrees = (value: number) => `${Math.round(value)}°`;

function SaveToSession({ analysis }: { analysis: Schemas['Analysis'] }) {
  const queryClient = useQueryClient();
  const current = useCurrentSession();
  const [reps, setReps] = useState(String(analysis.result.rep_count));
  const [weight, setWeight] = useState('');
  const input = parseSet(reps, weight);
  const save = useMutation({
    mutationFn: async (set: { reps: number; weight_kg: number | null }) => {
      const session = current.data ?? (await unwrap(api.POST('/v1/sessions', { body: {} })));
      return unwrap(
        api.POST('/v1/sessions/{id}/sets', {
          params: { path: { id: session.id } },
          body: { exercise_id: analysis.exercise_id, analysis_id: analysis.id, ...set },
        }),
      );
    },
    // Kể cả khi lỗi: buổi tập có thể đã được tạo trước khi ghi hiệp thất bại.
    onSettled: () =>
      Promise.all([
        queryClient.invalidateQueries({ queryKey: ['sessions'] }),
        queryClient.invalidateQueries({ queryKey: ['analyses', analysis.id] }),
      ]),
  });

  const sessionId = analysis.session_id;
  if (sessionId) {
    return (
      <Button title="Đã lưu, xem buổi tập" onPress={() => router.push(`/sessions/${sessionId}`)} />
    );
  }
  return (
    <Card>
      <Heading>Lưu vào buổi tập</Heading>
      <Field label="Số lần lặp" keyboardType="number-pad" value={reps} onChangeText={setReps} />
      <Field
        label="Mức tạ (kg, tùy chọn)"
        keyboardType="decimal-pad"
        value={weight}
        onChangeText={setWeight}
      />
      <Button
        kind="primary"
        title={current.data ? 'Lưu vào buổi đang tập' : 'Bắt đầu buổi tập và lưu'}
        disabled={!input || save.isPending || !current.isSuccess}
        onPress={() => input && save.mutate(input)}
      />
      <ErrorText error={save.error} />
    </Card>
  );
}

function Completed({ analysis }: { analysis: Schemas['Analysis'] }) {
  const { rep_count, summary, reps, observations: notes } = analysis.result;
  return (
    <>
      <Stats
        items={[
          ['Số lần lặp', rep_count],
          ...(summary
            ? ([
                ['Góc gối thấp nhất (TB)', degrees(summary.mean_min_knee_angle_deg)],
                ['Biên độ gối (TB)', degrees(summary.mean_knee_rom_deg)],
                ['Thân nghiêng nhất (TB)', degrees(summary.mean_max_trunk_lean_deg)],
              ] as [string, string][])
            : []),
        ]}
      />
      <Card>
        <Heading>Nhận xét</Heading>
        {notes.length === 0 ? (
          <Body>Mọi lần lặp đều xuống ngang gối và duỗi hết gối khi đứng lên.</Body>
        ) : (
          notes.map((o) => (
            <Body key={o.code}>
              {observations[o.code]}: lần {o.rep_indexes.join(', ')}
            </Body>
          ))
        )}
      </Card>
      <SaveToSession analysis={analysis} />
      <Card>
        <Heading>Từng lần lặp</Heading>
        {reps.map((rep) => (
          <Body key={rep.index}>
            Lần {rep.index}: {formatNumber(rep.end_s - rep.start_s)} giây, gối{' '}
            {degrees(rep.min_knee_angle_deg)}, hông {degrees(rep.min_hip_angle_deg)}, thân nghiêng{' '}
            {degrees(rep.max_trunk_lean_deg)}
          </Body>
        ))}
      </Card>
    </>
  );
}

export function AnalysisScreen({ id }: { id: string }) {
  const queryClient = useQueryClient();
  const query = useQuery({
    queryKey: ['analyses', id],
    queryFn: () => unwrap(api.GET('/v1/analyses/{id}', { params: { path: { id } } })),
  });
  const remove = useMutation({
    mutationFn: () => unwrap(api.DELETE('/v1/analyses/{id}', { params: { path: { id } } })),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['analyses', 'list'] });
      router.replace('/history');
    },
  });
  return (
    <Screen>
      <QueryView query={query}>
        {(analysis) => (
          <>
            <Heading>Kết quả {analysis.exercise_name}</Heading>
            <Body muted>{formatDateTime(analysis.created_at)}</Body>
            {analysis.result.reason ? (
              <Card>
                <Heading>Không đủ dữ liệu để đánh giá</Heading>
                <Body>{reasons[analysis.result.reason]}</Body>
                <Button title="Thử video khác" onPress={() => router.replace('/train')} />
              </Card>
            ) : (
              <Completed analysis={analysis} />
            )}
            <Body muted>
              Góc khớp được ước lượng từ video 2D nên có sai số, và các ngưỡng nhận xét chưa được
              chuyên gia kiểm định. Hệ thống không đánh giá{' '}
              {analysis.result.not_assessed.map((code) => notAssessed[code]).join(', ')}. Đây không
              phải tư vấn y tế.
            </Body>
            <Button
              title="Xóa kết quả này"
              disabled={remove.isPending}
              onPress={() => remove.mutate()}
            />
            <ErrorText error={remove.error} />
          </>
        )}
      </QueryView>
    </Screen>
  );
}
