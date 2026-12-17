import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { Link, useOutletContext } from 'react-router-dom'
import { api, apiResponse } from '../lib/api'
import { addDays, dateTimeLabel, localDayBoundary } from '../lib/dates'
import { ErrorMessage, Page } from '../components/ui/Page'
import { statusLabel } from '../i18n/ru'
import type { Lesson } from '../types/lesson'
import type { User } from '../types/user'

type HistoryData = {
  items: Lesson[]; next_offset: number | null
  summary: { completed: number; hours: number; active_students: number; cancelled: number }
}
const number = new Intl.NumberFormat('ru-RU')

export default function History() {
  const user = useOutletContext<User>()
  const [offset, setOffset] = useState(0)
  const [filter, setFilter] = useState({ start: '', end: '', status: '' })
  const params = new URLSearchParams()
  if (filter.start) params.set('start', localDayBoundary(filter.start, user.timezone))
  if (filter.end) params.set('end', localDayBoundary(addDays(filter.end, 1), user.timezone))
  if (filter.status) params.set('status', filter.status)
  const query = useQuery({ queryKey: ['history', params.toString(), offset],
    queryFn: () => api<HistoryData>('/lessons/history?' + params + '&offset=' + offset) })
  const download = useMutation({ mutationFn: async () => {
    const response = await apiResponse('/lessons/history.csv?' + params)
    const url = URL.createObjectURL(await response.blob())
    const link = document.createElement('a')
    link.href = url; link.download = 'linia-history.csv'; link.click()
    setTimeout(() => URL.revokeObjectURL(url), 1000)
  } })
  function update(key: keyof typeof filter, value: string) {
    setOffset(0); setFilter({ ...filter, [key]: value })
  }
  const summary = query.data?.summary
  return <Page title="История занятий" description="Проведённые уроки и отмены за выбранный период."
    actions={<button className="btn" disabled={download.isPending} onClick={() => download.mutate()}>Выгрузить CSV</button>}>
    <div className="stack">
      <ErrorMessage error={query.error || download.error} />
      {summary && <div className="stats">
        {[['Проведено', summary.completed], ['Часы занятий', summary.hours], ['Активные ученики', summary.active_students],
          ['Отмены', summary.cancelled]].map(([label, count]) => <div key={label} className="panel stat">
          <span>{label}</span><strong>{number.format(Number(count))}</strong>
        </div>)}
      </div>}
      <div className="panel row wrap">
        <label>С даты<input type="date" value={filter.start} onChange={event => update('start', event.target.value)} /></label>
        <label>По дату<input type="date" value={filter.end} onChange={event => update('end', event.target.value)} /></label>
        <label>Статус<select value={filter.status} onChange={event => update('status', event.target.value)}>
          <option value="">Все</option><option value="completed">Проведено</option><option value="cancelled">Отменено</option>
        </select></label>
      </div>
      {query.isPending && <p>Загрузка…</p>}
      {query.data?.items.length === 0 && <p className="panel hint">Занятий за этот период нет</p>}
      {!!query.data?.items.length && <div className="panel table-scroll"><table>
        <thead><tr><th>Тема</th><th>Начало</th><th>{user.role === 'tutor' ? 'Ученик' : 'Репетитор'}</th><th>Статус</th><th>Материалы</th></tr></thead>
        <tbody>{query.data.items.map(item => <tr key={item.id}>
          <td>{item.topic}</td><td>{dateTimeLabel(item.start, user.timezone)}</td>
          <td>{user.role === 'tutor' ? item.student_name : item.tutor_name}</td><td>{statusLabel[item.status]}</td>
          <td>{item.status === 'completed' ? <Link to={'/lessons/' + item.id + '/materials'}>Открыть</Link> : '—'}</td>
        </tr>)}</tbody>
      </table></div>}
      <div className="row">
        {offset > 0 && <button className="btn" onClick={() => setOffset(Math.max(0, offset - 50))}>Назад</button>}
        {query.data?.next_offset != null && <button className="btn" onClick={() => setOffset(query.data!.next_offset!)}>Далее</button>}
      </div>
    </div>
  </Page>
}
