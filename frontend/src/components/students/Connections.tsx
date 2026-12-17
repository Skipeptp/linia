import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useOutletContext } from 'react-router-dom'
import { subjects } from '../../config/subjects'
import { api, json } from '../../lib/api'
import { dateTimeLabel } from '../../lib/dates'
import type { Connection, List } from '../../types/api'
import type { User } from '../../types/user'
import { ErrorMessage, Page } from '../ui/Page'
import { Modal } from '../ui/Modal'

function Details({ id, user, close }: { id: number; user: User; close: () => void }) {
  const client = useQueryClient()
  const tutor = user.role === 'tutor'
  const detail = useQuery({ queryKey: ['connection', id], queryFn: () => api<Connection>('/users/connections/' + id) })
  function refresh() {
    client.invalidateQueries({ queryKey: ['connections'] })
    client.invalidateQueries({ queryKey: ['connection', id] })
  }
  const update = useMutation({ mutationFn: (data: { status?: string; subject?: string | null }) =>
    api('/users/connections/' + id, json('PATCH', data)), onSuccess: refresh })
  const note = useMutation({
    mutationFn: (text: string) => api('/users/connections/' + id + '/notes', json('POST', { text })), onSuccess: refresh,
  })
  const item = detail.data
  return <Modal title={item?.name ?? 'Карточка'} close={close}>
    <ErrorMessage error={detail.error || update.error || note.error} />
    {detail.isPending && <p>Загрузка…</p>}
    {item && <>
      <div className="row between"><span>Остаток занятий</span><strong>{item.balance}</strong></div>
      {item.next_lesson && <p>Ближайшее занятие {dateTimeLabel(item.next_lesson.start, user.timezone)}</p>}
      {tutor && <>
        <label>Статус<select value={item.status} disabled={update.isPending} onChange={event => update.mutate({ status: event.target.value })}>
          <option value="active">Активен</option><option value="paused">Пауза</option>
        </select></label>
        <label>Предмет<select value={item.subjects[0] ?? ''} disabled={update.isPending} onChange={event =>
          update.mutate({ subject: event.target.value || null })}>
          <option value="">Не выбран</option>
          {user.subjects.map(subject => <option key={subject} value={subject}>{subject}</option>)}
        </select></label>
        <h3>Личные заметки</h3>
        <div className="notes-list stack">
          {item.notes?.length === 0 && <p className="hint">Заметок пока нет</p>}
          {item.notes?.map(entry => <article className="message" key={entry.id}>
            <time dateTime={entry.created_at}>{dateTimeLabel(entry.created_at, user.timezone)}</time>
            <p>{entry.text}</p>
          </article>)}
        </div>
        <form className="form" onSubmit={event => {
          event.preventDefault()
          const form = event.currentTarget
          note.mutate(String(new FormData(form).get('text')), { onSuccess: () => form.reset() })
        }}>
          <label>Новая заметка<textarea name="text" maxLength={3000} required /></label>
          <button className="btn primary" disabled={note.isPending}>Сохранить заметку</button>
        </form>
      </>}
      <Link to={'/chat/' + item.user_id} className="btn">Открыть переписку</Link>
    </>}
  </Modal>
}

export function Connections() {
  const user = useOutletContext<User>()
  const tutor = user.role === 'tutor'
  const [dialog, setDialog] = useState(false)
  const [detail, setDetail] = useState<number | null>(null)
  const [q, setQ] = useState('')
  const [subject, setSubject] = useState('')
  const [status, setStatus] = useState('')
  const client = useQueryClient()
  const query = useQuery({
    queryKey: ['connections', q, subject, status],
    queryFn: () => api<List<Connection>>('/users/connections?' + new URLSearchParams({ q, subject, ...(status ? { status } : {}) })),
  })
  const add = useMutation({ mutationFn: (code: string) => api('/users/link', json('POST', { code })),
    onSuccess: () => { setDialog(false); client.invalidateQueries({ queryKey: ['connections'] }) },
  })
  return <Page title={tutor ? 'Мои ученики' : 'Мои репетиторы'}
    actions={<button className="btn primary" onClick={() => { add.reset(); setDialog(true) }}>Добавить по коду</button>}>
    <div className="stack">
      <div className="panel row wrap">
        <label>Поиск по имени<input value={q} onChange={event => setQ(event.target.value)} /></label>
        <label>Предмет<select value={subject} onChange={event => setSubject(event.target.value)}>
          <option value="">Все предметы</option>{(tutor ? user.subjects : subjects).map(value => <option key={value}>{value}</option>)}
        </select></label>
        {tutor && <label>Статус<select value={status} onChange={event => setStatus(event.target.value)}>
          <option value="">Все</option><option value="active">Активен</option><option value="paused">Пауза</option>
        </select></label>}
      </div>
      <ErrorMessage error={query.error} />
      {query.isPending && <p>Загрузка…</p>}
      {query.data?.items.length === 0 && <p className="panel hint">По этому запросу никого нет</p>}
      {!!query.data?.items.length && <div className="panel table-scroll"><table>
        <thead><tr><th>Имя</th>{tutor && <th>Класс</th>}<th>Предмет</th><th>Ближайшее занятие</th>
          {tutor && <><th>Проведено</th><th>Статус</th></>}</tr></thead>
        <tbody>{query.data.items.map(item => <tr key={item.id}>
          <td><button className="btn" onClick={() => setDetail(item.id)}>{item.name}</button></td>
          {tutor && <td>{item.grade ?? '—'}</td>}<td>{item.subjects.join(', ') || '—'}</td>
          <td>{item.next_lesson ? dateTimeLabel(item.next_lesson.start, user.timezone) : '—'}</td>
          {tutor && <><td>{item.completed}</td><td><span className="badge">{item.status === 'active' ? 'Активен' : 'Пауза'}</span></td></>}
        </tr>)}</tbody>
      </table></div>}
    </div>
    {dialog && <Modal title={tutor ? 'Добавить ученика' : 'Добавить репетитора'} close={() => setDialog(false)}>
      <form className="form" onSubmit={event => {
        event.preventDefault()
        add.mutate(String(new FormData(event.currentTarget).get('code')))
      }}>
        <ErrorMessage error={add.error} />
        <label>Код пользователя<input name="code" minLength={8} maxLength={8} required /></label>
        <button className="btn primary" disabled={add.isPending}>Добавить связь</button>
      </form>
    </Modal>}
    {detail !== null && <Details id={detail} user={user} close={() => setDetail(null)} />}
  </Page>
}
