import { useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';
import { useState } from 'react';

import { api, unwrap, type Schemas } from '../api/client';
import { formatDateTime, formatNumber, sessionStatus } from '../messages';
import { parseSet } from '../parseSet';
import { useExercises, useSessionMutation } from '../queries';
import { Body, Button, Card, Choice, ErrorText, Field, Heading, QueryView, Screen } from '../ui';

function AddSet({ sessionId }: { sessionId: string }) {
  const exercises = useExercises();
  const [exerciseId, setExerciseId] = useState<string>();
  const [reps, setReps] = useState('');
  const [weight, setWeight] = useState('');
  const input = parseSet(reps, weight);
  const add = useSessionMutation(sessionId, (body: Schemas['NewSet']) =>
    unwrap(api.POST('/v1/sessions/{id}/sets', { params: { path: { id: sessionId } }, body })),
  );
  return (
    <Card>
      <Heading>Thêm hiệp</Heading>
      <QueryView query={exercises}>
        {({ items }) => {
          const selected = exerciseId ?? items[0]?.id;
          return (
            <>
              <Choice
                label="Bài tập"
                value={selected ?? null}
                options={items.map((e) => ({ value: e.id, label: e.name }))}
                onChange={setExerciseId}
              />
              <Field
                label="Số lần lặp"
                keyboardType="number-pad"
                value={reps}
                onChangeText={setReps}
              />
              <Field
                label="Mức tạ (kg, tùy chọn)"
                keyboardType="decimal-pad"
                value={weight}
                onChangeText={setWeight}
              />
              <Button
                kind="primary"
                title="Lưu hiệp"
                disabled={!selected || !input || add.isPending}
                onPress={() => selected && input && add.mutate({ exercise_id: selected, ...input })}
              />
            </>
          );
        }}
      </QueryView>
      <ErrorText error={add.error} />
    </Card>
  );
}

export function SessionScreen({ id }: { id: string }) {
  const query = useQuery({
    queryKey: ['sessions', id],
    queryFn: () => unwrap(api.GET('/v1/sessions/{id}', { params: { path: { id } } })),
  });
  const end = useSessionMutation(id, (status: 'completed' | 'cancelled') =>
    unwrap(api.POST('/v1/sessions/{id}/end', { params: { path: { id } }, body: { status } })),
  );
  const removeSet = useSessionMutation(id, (setID: string) =>
    unwrap(api.DELETE('/v1/sessions/{id}/sets/{setID}', { params: { path: { id, setID } } })),
  );

  return (
    <Screen>
      <QueryView query={query}>
        {(session) => {
          const active = session.status === 'in_progress';
          return (
            <>
              <Body muted>
                {formatDateTime(session.started_at)} · {sessionStatus[session.status]}
              </Body>
              {session.sets.length === 0 && <Body>Chưa ghi hiệp nào.</Body>}
              {session.sets.map((set) => (
                <Card key={set.id}>
                  <Body>
                    {set.exercise_name}, hiệp {set.set_number}: {set.reps} lần
                    {set.weight_kg !== null && ` × ${formatNumber(set.weight_kg)} kg`}
                  </Body>
                  {set.analysis_id && (
                    <Button
                      title="Xem phân tích"
                      onPress={() => router.push(`/analyses/${set.analysis_id}`)}
                    />
                  )}
                  {active && (
                    <Button
                      title="Xóa hiệp"
                      label={`Xóa hiệp ${set.set_number} ${set.exercise_name}`}
                      disabled={removeSet.isPending}
                      onPress={() => removeSet.mutate(set.id)}
                    />
                  )}
                </Card>
              ))}
              <ErrorText error={end.error ?? removeSet.error} />
              {active && (
                <>
                  <AddSet sessionId={id} />
                  <Button title="Phân tích squat" onPress={() => router.push('/train')} />
                  <Button
                    kind="primary"
                    title="Hoàn thành buổi tập"
                    disabled={end.isPending}
                    onPress={() => end.mutate('completed')}
                  />
                  <Button
                    title="Hủy buổi tập"
                    disabled={end.isPending}
                    onPress={() => end.mutate('cancelled')}
                  />
                </>
              )}
            </>
          );
        }}
      </QueryView>
    </Screen>
  );
}
