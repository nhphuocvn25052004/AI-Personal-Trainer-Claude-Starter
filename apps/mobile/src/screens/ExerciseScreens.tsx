import { useQuery } from '@tanstack/react-query';
import { router } from 'expo-router';

import { api, unwrap } from '../api/client';
import { muscles } from '../messages';
import { useExercises } from '../queries';
import { Body, Button, Card, Heading, QueryView, Screen } from '../ui';

const muscleNames = (groups: string[]) => groups.map((m) => muscles[m] ?? m).join(', ');

export function ExercisesScreen() {
  return (
    <Screen>
      <QueryView query={useExercises()}>
        {({ items }) =>
          items.length === 0 ? (
            <Body>Chưa có bài tập nào.</Body>
          ) : (
            items.map((e) => (
              <Card key={e.id}>
                <Heading>{e.name}</Heading>
                <Body>{e.description}</Body>
                <Body muted>
                  Nhóm cơ: {muscleNames(e.muscle_groups)}
                  {e.analysis_supported && ' · Có phân tích video'}
                </Body>
                <Button
                  title="Xem cách thực hiện"
                  label={`Xem cách thực hiện ${e.name}`}
                  onPress={() => router.push(`/exercises/${e.slug}`)}
                />
              </Card>
            ))
          )
        }
      </QueryView>
    </Screen>
  );
}

export function ExerciseScreen({ slug }: { slug: string }) {
  const query = useQuery({
    queryKey: ['exercises', slug],
    queryFn: () => unwrap(api.GET('/v1/exercises/{slug}', { params: { path: { slug } } })),
  });
  return (
    <Screen>
      <QueryView query={query}>
        {(e) => (
          <>
            <Heading>{e.name}</Heading>
            <Body>{e.description}</Body>
            <Body muted>Nhóm cơ: {muscleNames(e.muscle_groups)}</Body>
            <Card>
              <Heading>Cách thực hiện</Heading>
              {e.instructions.map((step, i) => (
                <Body key={step}>
                  {i + 1}. {step}
                </Body>
              ))}
            </Card>
            {e.analysis_supported ? (
              <Button
                kind="primary"
                title="Phân tích video"
                onPress={() => router.push('/train')}
              />
            ) : (
              <Body muted>Bài tập này chưa có phân tích video.</Body>
            )}
          </>
        )}
      </QueryView>
    </Screen>
  );
}
