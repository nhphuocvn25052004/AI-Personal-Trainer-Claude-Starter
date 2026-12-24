import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useNavigate } from 'react-router'

import { api, unwrap } from './api/client'

export const useMe = () => useQuery({ queryKey: ['me'], queryFn: () => unwrap(api.GET('/v1/me')) })

export const useExercises = () =>
  useQuery({
    queryKey: ['exercises'],
    queryFn: () => unwrap(api.GET('/v1/exercises')),
    staleTime: 5 * 60_000,
  })

export const useCurrentSession = () =>
  useQuery({
    queryKey: ['sessions', 'current'],
    queryFn: async () => {
      const page = await unwrap(
        api.GET('/v1/sessions', { params: { query: { status: 'in_progress', limit: 1 } } }),
      )
      return page.items[0] ?? null
    },
  })

export const useProgress = (weeks: number) =>
  useQuery({
    queryKey: ['progress', weeks],
    queryFn: () =>
      unwrap(
        api.GET('/v1/progress', {
          params: { query: { weeks, tz: Intl.DateTimeFormat().resolvedOptions().timeZone } },
        }),
      ),
  })

export function useStartSession() {
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  return useMutation({
    mutationFn: () => unwrap(api.POST('/v1/sessions', { body: {} })),
    onSuccess: async (session) => {
      await queryClient.invalidateQueries({ queryKey: ['sessions'] })
      await navigate(`/sessions/${session.id}`)
    },
  })
}
