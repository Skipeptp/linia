import { useEffect, useRef } from 'react'
import { useInfiniteQuery, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { NavLink, useOutletContext, useParams } from 'react-router-dom'
import { ErrorMessage, Page } from '../components/ui/Page'
import { Avatar } from '../components/ui/Avatar'
import { api, json } from '../lib/api'
import { dateTimeLabel } from '../lib/dates'
import type { List } from '../types/api'
import type { User } from '../types/user'

type Dialog = { user_id: number; name: string; last_text: string | null; unread: number }
type Message = { id: number; sender_id: number; recipient_id: number; text: string; created_at: string; read: boolean }

function Conversation({ dialog, user }: { dialog: Dialog; user: User }) {
  const client = useQueryClient()
  const stack = useRef<HTMLDivElement>(null)
  const endpoint = '/chat/dialogs/' + dialog.user_id
  const key = ['direct', dialog.user_id]
  const { data, error, isPending, fetchNextPage, hasNextPage, isFetchingNextPage } = useInfiniteQuery({
    queryKey: key, initialPageParam: null as number | null,
    queryFn: ({ pageParam }) => api<{ items: Message[]; next_before: number | null }>(endpoint + (pageParam ? '?before=' + pageParam : '')),
    getNextPageParam: page => page.next_before,
  })
  const read = useMutation({ mutationFn: () => api(endpoint + '/read', json('POST')),
    onSuccess: () => client.invalidateQueries({ queryKey: ['dialogs'] }) })
  const send = useMutation({ mutationFn: (text: string) => api<Message>(endpoint, json('POST', { text })),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: key })
      client.invalidateQueries({ queryKey: ['dialogs'] })
    },
  })
  const newest = data?.pages[0]?.items.at(-1)?.id
  useEffect(() => {
    if (stack.current) stack.current.scrollTop = stack.current.scrollHeight
  }, [newest])
  useEffect(() => {
    if (!dialog.unread || isPending) return
    const mark = () => { if (!document.hidden) read.mutate() }
    mark()
    document.addEventListener('visibilitychange', mark)
    return () => document.removeEventListener('visibilitychange', mark)
  // Recheck when newer messages arrive, including after reconnect.
  }, [dialog.unread, dialog.user_id, newest, isPending])
  const messages = data?.pages.slice().reverse().flatMap(page => page.items) ?? []
  return <section className="panel stack">
    <div className="row"><Avatar name={dialog.name} /><h2>{dialog.name}</h2></div>
    <ErrorMessage error={error || send.error} />
    {isPending && <p>Загрузка…</p>}
    {hasNextPage && <button className="btn" disabled={isFetchingNextPage} onClick={() => fetchNextPage()}>Ранние сообщения</button>}
    <div ref={stack} className="messages direct-messages" role="log">
      {!isPending && messages.length === 0 && <p className="hint">Сообщений пока нет</p>}
      {messages.map(item => <article key={item.id} className={'message' + (item.sender_id === user.id ? ' mine' : '')}>
        <time dateTime={item.created_at}>{dateTimeLabel(item.created_at, user.timezone)}</time>
        <p>{item.text}</p>
      </article>)}
    </div>
    <form className="form" onSubmit={event => {
      event.preventDefault()
      const form = event.currentTarget
      const value = String(new FormData(form).get('text')).trim()
      if (value) send.mutate(value, { onSuccess: () => form.reset() })
    }}>
      <label>Сообщение<textarea name="text" maxLength={2000} required /></label>
      <button className="btn primary" disabled={send.isPending}>Отправить</button>
    </form>
  </section>
}

export default function DirectChat() {
  const user = useOutletContext<User>()
  const { userId } = useParams()
  const dialogs = useQuery({ queryKey: ['dialogs'], queryFn: () => api<List<Dialog>>('/chat/dialogs') })
  const selected = userId ? dialogs.data?.items.find(dialog => dialog.user_id === Number(userId)) : undefined
  return <Page title="Личная переписка">
    <ErrorMessage error={dialogs.error} />
    <div className="direct-layout">
      <nav className="panel stack dialog-list" aria-label="Диалоги">
        <h2>Диалоги</h2>
        {dialogs.isPending && <p>Загрузка…</p>}
        {dialogs.data?.items.length === 0 && <p className="hint">Добавьте связь по коду, чтобы начать диалог.</p>}
        {dialogs.data?.items.map(dialog => <NavLink key={dialog.user_id} to={'/chat/' + dialog.user_id} className="dialog-link row">
          <Avatar name={dialog.name} />
          <span><strong>{dialog.name}</strong>{dialog.last_text && <small>{dialog.last_text}</small>}</span>
          {dialog.unread > 0 && <span className="badge" aria-label={'Непрочитанных: ' + dialog.unread}>{dialog.unread}</span>}
        </NavLink>)}
      </nav>
      {selected ? <Conversation key={selected.user_id} dialog={selected} user={user} /> :
        <p className="panel hint">{userId && !dialogs.isPending ? 'Диалог не найден.' : 'Выберите диалог.'}</p>}
    </div>
  </Page>
}
