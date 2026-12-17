import { useInfiniteQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useOutletContext } from 'react-router-dom'
import { ErrorMessage, Page } from '../components/ui/Page'
import { notificationTypes } from '../config/notificationTypes'
import { api, json } from '../lib/api'
import { dateTimeLabel } from '../lib/dates'
import type { Inbox } from '../types/notification'
import type { User } from '../types/user'

export default function Notifications() {
  const user = useOutletContext<User>()
  const client = useQueryClient()
  const inbox = useInfiniteQuery({
    queryKey: ['notifications', 'pages'], initialPageParam: null as number | null,
    queryFn: ({ pageParam }) => api<Inbox>('/notifications' + (pageParam ? '?before=' + pageParam : '')),
    getNextPageParam: page => page.next_before,
  })
  const read = useMutation({ mutationFn: () => api('/notifications/read-all', json('POST')),
    onSuccess: () => client.invalidateQueries({ queryKey: ['notifications'] }) })
  const items = inbox.data?.pages.flatMap(page => page.items) ?? []
  const unread = inbox.data?.pages[0]?.unread ?? 0
  return <Page title="Уведомления" actions={<button className="btn" disabled={!unread || read.isPending}
    onClick={() => read.mutate()}>Прочитать все</button>}>
    <div className="stack">
      <ErrorMessage error={inbox.error || read.error} />
      {inbox.isPending && <p>Загрузка…</p>}
      {!inbox.isPending && items.length === 0 && <p className="panel hint">Уведомлений пока нет</p>}
      {items.map(item => <article key={item.id} className={'panel notification ' + (item.read ? '' : 'unread')}>
        <div className="row between wrap"><strong>{notificationTypes[item.kind] ?? 'Уведомление'}</strong>
          <time className="hint" dateTime={item.created_at}>{dateTimeLabel(item.created_at, user.timezone)}</time></div>
        <Link to={item.url}>{item.text}</Link>
      </article>)}
      {inbox.hasNextPage && <button className="btn" disabled={inbox.isFetchingNextPage} onClick={() => inbox.fetchNextPage()}>Ещё уведомления</button>}
    </div>
  </Page>
}
