import { useEffect, useRef, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useOutletContext, useParams } from 'react-router-dom'
import { Board } from '../components/board/Board'
import { LessonChat } from '../components/chat/LessonChat'
import { FinishAction } from '../components/classroom/CompleteLesson'
import { Attachments } from '../components/classroom/Attachments'
import { Voice } from '../components/classroom/Voice'
import { useVoice } from '../components/classroom/useVoice'
import { ErrorMessage, Page } from '../components/ui/Page'
import { api } from '../lib/api'
import { useChannel } from '../lib/websocket'
import { dateTimeLabel } from '../lib/dates'
import type { BoardChange, BoardState, Element, LessonMessage, Participant, RoomEvent } from '../types/board'
import type { Lesson } from '../types/lesson'
import type { User } from '../types/user'

const labels = {
  connecting: 'Подключение…', connected: 'На связи', offline: 'Восстанавливаем соединение…',
  closed: 'Комната закрыта', denied: 'Доступ к комнате закрыт',
}
const empty: BoardState = { revision: 0, background: 'grid', elements: [] }

function Room({ lesson, user }: { lesson: Lesson; user: User }) {
  const [state, setState] = useState<BoardState>(empty)
  const [participants, setParticipants] = useState<Participant[]>([])
  const [messages, setMessages] = useState<LessonMessage[]>([])
  const [error, setError] = useState('')
  const [draft, setDraft] = useState<Element | null>(null)
  const [ready, setReady] = useState(false)
  const [started, setStarted] = useState(() => Date.now() >= Date.parse(lesson.start))
  useEffect(() => {
    if (started) return
    const delay = Math.min(2147483647, Math.max(0, Date.parse(lesson.start) - Date.now()))
    const timer = setTimeout(() => setStarted(true), delay)
    return () => clearTimeout(timer)
  }, [lesson.start, started])
  const [iceServers, setIceServers] = useState<RTCIceServer[]>([])
  const voiceInput = useRef<ReturnType<typeof useVoice> | null>(null)
  const queue = useRef(new Map<string, Record<string, unknown>>())
  const room = useChannel<RoomEvent>('/ws/room/' + lesson.id, (event, send) => {
    if (event.type === 'rtc') {
      voiceInput.current?.receive(event)
    } else if (event.type === 'snapshot') {
      setIceServers(event.ice_servers ?? [])
      setState(event); setMessages(event.chat); setParticipants(event.participants); setReady(true)
      queue.current.forEach(command => send(command))
    } else if (event.type === 'board.state') {
      setState(previous => event.revision >= previous.revision ? event : previous)
      const command = queue.current.get(event.op_id)
      if (command?.element) setDraft(value => value?.id === (command.element as Element).id ? null : value)
      queue.current.delete(event.op_id)
    } else if (event.type === 'chat.message') {
      queue.current.delete(event.op_id)
      setMessages(previous => previous.some(message => message.id === event.message.id) ? previous : [...previous, event.message])
    } else {
      if (event.op_id) {
        queue.current.delete(event.op_id)
        setDraft(null)
      }
      setError(event.detail)
    }
  })
  const disabled = room.status !== 'connected' || !ready
  const voice = useVoice(!disabled, user.role === 'tutor', iceServers, room.send)
  voiceInput.current = voice
  useEffect(() => {
    if (room.status === 'closed' || room.status === 'denied') voiceInput.current?.stopMic()
  }, [room.status])
  function command(type: string, payload: Record<string, unknown>) {
    if (disabled) return false
    const op_id = crypto.randomUUID()
    const value = { type, op_id, ...payload }
    if (!room.send(value)) return false
    setError('')
    queue.current.set(op_id, value)
    return true
  }
  function boardChange(change: BoardChange) {
    const sent = command('board', change)
    if (sent && 'element' in change) setDraft(change.element)
    return sent
  }
  return <Page title={lesson.topic} description={dateTimeLabel(lesson.start, user.timezone)}
    actions={<div className="row wrap">
      <Link className="btn" to="/schedule">В расписание</Link>
      {user.role === 'tutor' && started &&
        (lesson.status === 'planned' || lesson.status === 'in_progress') && <FinishAction lesson={lesson} />}
      {lesson.status === 'completed' && <Link className="btn" to={'/lessons/' + lesson.id + '/materials'}>Материалы</Link>}
    </div>}>
    <div className="row wrap room-status"><span className="badge" role="status">{labels[room.status]}</span>
    </div>
    <div className="room-status"><Voice participants={participants} userId={user.id} disabled={disabled} voice={voice} /></div>
    {error && <p className="error" role="alert">{error}</p>}
    <div className="classroom">
      <Board state={state} draft={draft} change={boardChange} tutor={user.role === 'tutor'} disabled={disabled} />
      <div className="stack">
        <LessonChat messages={messages} participants={participants} userId={user.id} timezone={user.timezone}
          send={text => command('chat.send', { text })} disabled={disabled} />
        <Attachments lessonId={lesson.id} tutor={user.role === 'tutor'} disabled={disabled}
          insert={element => boardChange({ action: 'add', element })} />
      </div>
    </div>
  </Page>
}

export default function Classroom() {
  const user = useOutletContext<User>()
  const { lessonId } = useParams()
  const query = useQuery({ queryKey: ['lesson', lessonId], queryFn: () => api<Lesson>('/lessons/' + lessonId) })
  if (query.error) return <ErrorMessage error={query.error} />
  if (!query.data) return <p aria-busy="true">Загрузка занятия…</p>
  return <Room key={query.data.id} lesson={query.data} user={user} />
}
