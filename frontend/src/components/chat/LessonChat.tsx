import { useEffect, useRef } from 'react'
import type { LessonMessage, Participant } from '../../types/board'
import { timeLabel } from '../../lib/dates'

export function LessonChat({ messages, participants, userId, timezone, send, disabled }: {
  messages: LessonMessage[]; participants: Participant[]; userId: number; timezone: string;
  send?: (text: string) => boolean; disabled?: boolean
}) {
  const scroll = useRef<HTMLDivElement>(null)
  useEffect(() => { if (scroll.current) scroll.current.scrollTop = scroll.current.scrollHeight }, [messages.length])
  return <section className="panel stack">
    <h2>Чат занятия</h2>
    <div className="messages" role="log" ref={scroll}>
      {!messages.length && <p className="hint">Сообщений пока нет</p>}
      {messages.map(item => <article key={item.id} className={'message' + (item.sender_id === userId ? ' mine' : '')}>
        <header className="row between"><strong>{participants.find(person => person.id === item.sender_id)?.name ?? 'Участник'}</strong>
          <time dateTime={item.created_at}>{timeLabel(item.created_at, timezone)}</time></header>
        <p>{item.text}</p>
      </article>)}
    </div>
    {send && <form className="form" onSubmit={event => {
      event.preventDefault()
      const text = String(new FormData(event.currentTarget).get('text')).trim()
      if (text && send(text)) event.currentTarget.reset()
    }}>
      <label>Сообщение<textarea name="text" maxLength={2000} required disabled={disabled} /></label>
      <button className="btn primary" disabled={disabled}>Отправить</button>
    </form>}
  </section>
}
