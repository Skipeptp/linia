import { useEffect, useState, type FormEvent } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useOutletContext } from 'react-router-dom'
import { CompleteLesson } from '../components/classroom/CompleteLesson'
import { Calendar } from '../components/schedule/Calendar'
import { ErrorMessage, Page } from '../components/ui/Page'
import { Icon } from '../components/ui/Icon'
import { Modal } from '../components/ui/Modal'
import { statusLabel } from '../i18n/ru'
import { api, json } from '../lib/api'
import { addDays, dateKey, dateTimeLabel, dayLabel, localDayBoundary, localInput, monday, utcFromLocal } from '../lib/dates'
import type { CalendarData, Slot } from '../types/lesson'
import type { User } from '../types/user'

export default function Schedule() {
  const user = useOutletContext<User>()
  const zone = user.timezone
  const [clock, setClock] = useState(Date.now)
  const today = dateKey(clock, zone)
  const [day, setDay] = useState(today)
  const [week, setWeek] = useState(() => !window.matchMedia('(max-width: 620px)').matches)
  const [selected, setSelected] = useState<Slot | 'new' | null>(null)
  const [completing, setCompleting] = useState<number | null>(null)
  const [editing, setEditing] = useState(false)
  const [notice, setNotice] = useState('')
  const [formError, setFormError] = useState('')
  const client = useQueryClient()
  const first = week ? monday(day) : day
  const days = Array.from({ length: week ? 7 : 1 }, (_, index) => addDays(first, index))
  const query = useQuery({
    queryKey: ['calendar', first, days.length, zone],
    queryFn: () => api<CalendarData>('/slots?' + new URLSearchParams({
      start: localDayBoundary(first, zone), end: localDayBoundary(addDays(first, days.length), zone),
    })),
    refetchInterval: 30_000,
  })
  const operation = useMutation({
    mutationFn: ({ path, method, data }: { path: string; method: string; data?: unknown }) => api(path, json(method, data)),
    onSuccess: () => {
      client.invalidateQueries({ queryKey: ['calendar'] })
      setSelected(null)
      setNotice('Расписание обновлено')
    },
  })
  useEffect(() => {
    const timer = setInterval(() => setClock(Date.now()), 10_000)
    return () => clearInterval(timer)
  }, [])
  useEffect(() => {
    if (!notice) return
    const timer = setTimeout(() => setNotice(''), 3500)
    return () => clearTimeout(timer)
  }, [notice])
  const isTutor = user.role === 'tutor'
  const slot = selected === 'new' ? null : selected
  const lesson = slot?.lesson
  const future = slot && Date.parse(slot.start) > clock
  const period = week
    ? dayLabel(first, { day: 'numeric', month: 'short' }) + ' – ' + dayLabel(days[6], { day: 'numeric', month: 'long', year: 'numeric' })
    : dayLabel(day, { weekday: 'long', day: 'numeric', month: 'long', year: 'numeric' })
  const start = slot ? localInput(slot.start, zone) : (day < today ? today : day) + 'T15:00'
  const end = slot ? localInput(slot.end, zone) : (day < today ? today : day) + 'T16:00'
  function open(value: Slot | 'new') {
    operation.reset()
    setFormError('')
    setEditing(value === 'new')
    setSelected(value)
  }
  function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const fields = new FormData(event.currentTarget)
    try {
      const data = { start: utcFromLocal(String(fields.get('start')), zone),
        end: utcFromLocal(String(fields.get('end')), zone), topic: fields.get('topic') }
      setFormError('')
      operation.mutate({ path: slot ? '/slots/' + slot.id : '/slots', method: slot ? 'PATCH' : 'POST', data })
    } catch (error) { setFormError(error instanceof Error ? error.message : 'Проверьте время') }
  }
  return <Page title="Расписание" description={isTutor ? 'Управляйте слотами и записями на занятия.' : 'Записывайтесь на свободное время у своих репетиторов.'}
    actions={isTutor && <button className="btn primary" onClick={() => open('new')}><Icon name="plus" />Добавить слот</button>}>
    <div className="calendar-toolbar panel row wrap between">
      <div className="row wrap">
        <button className="btn icon" aria-label="Предыдущий период" onClick={() => setDay(addDays(day, week ? -7 : -1))}><Icon name="left" /></button>
        <button className="btn icon" aria-label="Следующий период" onClick={() => setDay(addDays(day, week ? 7 : 1))}><Icon name="right" /></button>
        <button className="btn" onClick={() => setDay(today)}>Сегодня</button>
        <strong className="period">{period}</strong>
      </div>
      <div className="row wrap"><span className="hint">{zone}</span>
        <button className="btn" aria-pressed={week} onClick={() => setWeek(true)}>Неделя</button>
        <button className="btn" aria-pressed={!week} onClick={() => setWeek(false)}>День</button>
      </div>
    </div>
    <ErrorMessage error={query.error} />
    {query.isPending ? <p className="panel" aria-busy="true">Загрузка расписания…</p> :
      <Calendar days={days} slots={query.data?.items ?? []} today={today} time={clock} zone={zone}
        open={open} onDay={value => { setDay(value); setWeek(false) }} />}
    {selected && <Modal title={editing ? slot ? 'Изменить слот' : 'Новый слот' : slot?.topic ?? 'Занятие'} close={() => setSelected(null)}>
      <ErrorMessage error={operation.error} />
      {editing ? <form className="form" onSubmit={save}>
        {formError && <p className="error" role="alert">{formError}</p>}
        <label>Тема<input name="topic" defaultValue={slot?.topic} maxLength={160} required /></label>
        <label>Начало<input type="datetime-local" name="start" defaultValue={start} required /></label>
        <label>Конец<input type="datetime-local" name="end" defaultValue={end} required /></label>
        <button className="btn primary" disabled={operation.isPending}>Сохранить</button>
      </form> : slot && <div className="stack">
        <p>{dateTimeLabel(slot.start, zone)} – {dateTimeLabel(slot.end, zone)}</p>
        <p>{isTutor ? lesson?.student_name ?? 'Свободный слот' : slot.tutor_name}</p>
        {lesson && <span className="badge">{statusLabel[lesson.status]}</span>}
        <div className="row wrap">
          {!isTutor && !lesson && future && <button className="btn primary" disabled={operation.isPending}
            onClick={() => operation.mutate({ path: '/slots/' + slot.id + '/book', method: 'POST' })}>Записаться</button>}
          {lesson && future && <button className="btn" disabled={operation.isPending}
            onClick={() => operation.mutate({ path: '/lessons/' + lesson.id + '/cancel', method: 'POST' })}>Отменить запись</button>}
          {isTutor && future && <>
            <button className="btn" onClick={() => { operation.reset(); setEditing(true) }}>Изменить</button>
            <button className="btn danger" disabled={operation.isPending} onClick={() =>
              operation.mutate({ path: '/slots/' + slot.id, method: 'DELETE' })}>Удалить слот</button>
          </>}
          {lesson && (lesson.status === 'planned' || lesson.status === 'in_progress') &&
            (Date.parse(lesson.entry_at) <= clock && clock < Date.parse(lesson.end)
              ? <Link className="btn primary" to={'/lessons/' + lesson.id}>Войти на урок</Link>
              : <button className="btn" disabled title={'Вход с ' + dateTimeLabel(lesson.entry_at, zone)}>Войти на урок</button>)}
          {isTutor && lesson && !future && lesson.status !== 'completed' && lesson.status !== 'cancelled' &&
            <button className="btn primary" onClick={() => { setSelected(null); setCompleting(lesson.id) }}>Завершить занятие</button>}
          {lesson?.status === 'completed' && <Link className="btn" to={'/lessons/' + lesson.id + '/materials'}>Материалы</Link>}
        </div>
      </div>}
    </Modal>}
    {completing !== null && <CompleteLesson id={completing} onClose={() => setCompleting(null)} />}
    {notice && <p className="toast" role="status">{notice}</p>}
  </Page>
}
