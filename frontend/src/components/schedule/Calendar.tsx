import { addDays, dateKey, dayLabel, localDayBoundary, minuteOfDay, timeLabel } from '../../lib/dates'
import type { Slot } from '../../types/lesson'

export function Calendar({ days, slots, today, time, zone, open, onDay }: {
  days: string[]; slots: Slot[]; today: string; time: number; zone: string; open: (slot: Slot) => void; onDay: (day: string) => void
}) {
  const visible = new Set(days)
  const starts = slots.map(slot => visible.has(dateKey(slot.start, zone)) ? minuteOfDay(slot.start, zone) : 0)
  const ends = slots.map(slot => visible.has(dateKey(slot.end, zone)) ? minuteOfDay(slot.end, zone) : 1440)
  const from = Math.min(8, Math.floor(Math.min(480, ...starts) / 60))
  const to = Math.max(21, Math.ceil(Math.max(1260, ...ends) / 60))
  const hours = Array.from({ length: to - from }, (_, index) => index + from)
  const cellHeight = 58
  const bodyHeight = hours.length * cellHeight
  const showNow = visible.has(today) && minuteOfDay(new Date(time).toISOString(), zone) >= from * 60
    && minuteOfDay(new Date(time).toISOString(), zone) < to * 60
  const top = (minute: number) => (minute / 60 - from) * cellHeight
  const minutes = (value: string, day: string, edge: number) => dateKey(value, zone) === day ? minuteOfDay(value, zone) : edge
  return <section className="calendar-scroll" aria-label="Календарь занятий">
    <div className={'calendar ' + (days.length > 1 ? 'week' : 'day')} style={{ gridTemplateColumns: '58px repeat(' + days.length + ', minmax(0, 1fr))' }}>
      <div className="calendar-head zone-label">Время</div>
      {days.map(day => <button key={day} type="button" className={'calendar-head day-label' + (day === today ? ' today-head' : '')}
        onClick={() => onDay(day)} aria-label={dayLabel(day, { weekday: 'long', day: 'numeric', month: 'long' })}>
        <span>{dayLabel(day, { weekday: 'short' })}</span><strong>{Number(day.slice(8))}</strong>
      </button>)}
      <div className="calendar-hours">{hours.map(hour => <span key={hour} style={{ height: cellHeight }}>{String(hour).padStart(2, '0')}:00</span>)}</div>
      {days.map(day => {
        const midnight = Date.parse(localDayBoundary(day, zone))
        const next = Date.parse(localDayBoundary(addDays(day, 1), zone))
        const daySlots = slots.filter(slot => Date.parse(slot.start) < next && Date.parse(slot.end) > midnight)
        const columns: number[] = []
        const positioned = daySlots.map(slot => {
          const start = Math.max(from * 60, minutes(slot.start, day, 0))
          const end = Math.min(to * 60, minutes(slot.end, day, 1440))
          let column = columns.findIndex(value => value <= start)
          if (column < 0) column = columns.length
          columns[column] = end
          return { slot, start, end, column }
        })
        return <div key={day} className={'calendar-column' + (day === today ? ' today-col' : '')} style={{ height: bodyHeight }}>
          {hours.map(hour => <span className="calendar-rule" key={hour} style={{ top: top(hour * 60) }} />)}
          {positioned.map(({ slot, start, end, column }) => <button type="button" key={slot.id}
            className={'calendar-slot ' + (slot.lesson?.status === 'completed' ? 'finished' : slot.lesson ? 'booked' : 'free')}
            style={{ top: top(start) + 2, height: Math.max(22, top(end) - top(start) - 4),
              width: 'calc(' + 100 / columns.length + '% - 6px)', left: 'calc(' + column * 100 / columns.length + '% + 3px)' }}
            onClick={() => open(slot)}>
            <strong>{slot.topic}</strong><span>{timeLabel(slot.start, zone)}–{timeLabel(slot.end, zone)}</span>
            <span>{slot.lesson?.student_name ?? 'Свободно'}</span>
          </button>)}
          {day === today && showNow && <span className="calendar-now" aria-label="Текущее время"
            style={{ top: top(minuteOfDay(new Date(time).toISOString(), zone)) }} />}
        </div>
      })}
    </div>
  </section>
}
