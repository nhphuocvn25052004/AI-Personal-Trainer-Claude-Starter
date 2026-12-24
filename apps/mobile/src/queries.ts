import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { router } from 'expo-router';

import { api, unwrap, type Schemas } from './api/client';

export const useMe = () => useQuery({ queryKey: ['me'], queryFn: () => unwrap(api.GET('/v1/me')) });

export const useExercises = () =>
  useQuery({ queryKey: ['exercises'], queryFn: () => unwrap(api.GET('/v1/exercises')) });

export const useCurrentSession = () =>
  useQuery({
    queryKey: ['sessions', 'current'],
    queryFn: async () => {
      const page = await unwrap(
        api.GET('/v1/sessions', { params: { query: { status: 'in_progress', limit: 1 } } }),
      );
      return page.items[0] ?? null;
    },
  });

export const useProgress = (weeks: number) =>
  useQuery({
    queryKey: ['progress', weeks],
    queryFn: () =>
      unwrap(
        api.GET('/v1/progress', {
          params: { query: { weeks, tz: Intl.DateTimeFormat().resolvedOptions().timeZone } },
        }),
      ),
  });

export function useStartSession() {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn: () => unwrap(api.POST('/v1/sessions', { body: {} })),
    onSuccess: async (session) => {
      await queryClient.invalidateQueries({ queryKey: ['sessions'] });
      router.push(`/sessions/${session.id}`);
    },
  });
}

/** Thao tác trả về buổi tập mới nhất: cập nhật cache và làm mới danh sách, tiến độ. */
export function useSessionMutation<V>(
  id: string,
  mutationFn: (input: V) => Promise<Schemas['Session']>,
) {
  const queryClient = useQueryClient();
  return useMutation({
    mutationFn,
    onSuccess: async (session) => {
      queryClient.setQueryData(['sessions', id], session);
      await Promise.all([
        queryClient.invalidateQueries({ queryKey: ['sessions'] }),
        queryClient.invalidateQueries({ queryKey: ['progress'] }),
      ]);
    },
  });
}
