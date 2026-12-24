import { useInfiniteQuery } from '@tanstack/react-query';
import { router, type Href } from 'expo-router';

import { api, unwrap } from '../api/client';
import { formatDateTime, sessionStatus } from '../messages';
import { Body, Button, Card, ErrorText, Heading, Loading, Screen } from '../ui';

type Page<T> = { items: T[]; next_cursor: string | null };

function PagedList<T extends { id: string }>({
  queryKey,
  load,
  empty,
  describe,
}: {
  queryKey: string[];
  load: (cursor?: string) => Promise<Page<T>>;
  empty: string;
  describe: (item: T) => { title: string; detail: string; href: Href };
}) {
  const query = useInfiniteQuery({
    queryKey,
    queryFn: ({ pageParam }) => load(pageParam),
    initialPageParam: undefined as string | undefined,
    getNextPageParam: (page) => page.next_cursor ?? undefined,
  });
  const items = query.data?.pages.flatMap((page) => page.items) ?? [];
  return (
    <>
      {query.isPending && <Loading />}
      {query.isSuccess && items.length === 0 && <Body>{empty}</Body>}
      {items.map((item) => {
        const { title, detail, href } = describe(item);
        return (
          <Card key={item.id}>
            <Body>{title}</Body>
            <Body muted>{detail}</Body>
            <Button title="Xem" label={`Xem ${title}`} onPress={() => router.push(href)} />
          </Card>
        );
      })}
      <ErrorText error={query.error} />
      {(query.hasNextPage || query.isError) && (
        <Button
          title={query.isError ? 'Thử lại' : 'Xem thêm'}
          disabled={query.isFetching}
          onPress={() => void (query.data ? query.fetchNextPage() : query.refetch())}
        />
      )}
    </>
  );
}

export function HistoryScreen() {
  return (
    <Screen>
      <Heading>Buổi tập</Heading>
      <PagedList
        queryKey={['sessions', 'list']}
        empty="Chưa có buổi tập nào."
        load={(cursor) => unwrap(api.GET('/v1/sessions', { params: { query: { cursor } } }))}
        describe={(s) => ({
          title: formatDateTime(s.started_at),
          detail: `${sessionStatus[s.status]} · ${s.set_count} hiệp · ${s.total_reps} lần`,
          href: `/sessions/${s.id}`,
        })}
      />
      <Heading>Kết quả phân tích</Heading>
      <PagedList
        queryKey={['analyses', 'list']}
        empty="Chưa có kết quả phân tích nào."
        load={(cursor) => unwrap(api.GET('/v1/analyses', { params: { query: { cursor } } }))}
        describe={(a) => ({
          title: `${a.exercise_name}, ${formatDateTime(a.created_at)}`,
          detail: a.status === 'completed' ? `${a.rep_count} lần` : 'Không đủ dữ liệu',
          href: `/analyses/${a.id}`,
        })}
      />
    </Screen>
  );
}
