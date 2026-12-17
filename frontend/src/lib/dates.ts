function parts(value: Date, zone: string) {
  const format = new Intl.DateTimeFormat('sv-SE', {
    timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit', hour: '2-digit',
    minute: '2-digit', hourCycle: 'h23',
  })
  return format.format(value).replace(' ', 'T')
}

export function localInput(value: string | number | Date, zone: string) {
  return parts(new Date(value), zone)
}

export function utcFromLocal(value: string, zone: string) {
  const target = Date.parse(value + ':00Z')
  let result = target
  for (let attempt = 0; attempt < 4; attempt++) {
    const actual = parts(new Date(result), zone)
    if (actual === value) return new Date(result).toISOString()
    result += target - Date.parse(actual + ':00Z')
  }
  throw new Error('В этот день выбранного местного времени нет')
}

export function dateKey(value: string | number | Date, zone: string) {
  return localInput(value, zone).slice(0, 10)
}

function asUtc(day: string) { return new Date(day + 'T12:00:00Z') }

export function addDays(day: string, count: number) {
  const date = asUtc(day)
  date.setUTCDate(date.getUTCDate() + count)
  return date.toISOString().slice(0, 10)
}

export function monday(day: string) {
  return addDays(day, -(asUtc(day).getUTCDay() + 6) % 7)
}

export function dayLabel(day: string, options: Intl.DateTimeFormatOptions) {
  return new Intl.DateTimeFormat('ru-RU', { timeZone: 'UTC', ...options }).format(asUtc(day))
}

export function timeLabel(value: string, timezone: string) {
  return new Intl.DateTimeFormat('ru-RU', { timeZone: timezone, hour: '2-digit', minute: '2-digit' }).format(new Date(value))
}

export function dateTimeLabel(value: string, timezone: string) {
  return new Intl.DateTimeFormat('ru-RU', { timeZone: timezone, dateStyle: 'medium', timeStyle: 'short' }).format(new Date(value))
}

export function minuteOfDay(value: string, timezone: string) {
  const time = localInput(value, timezone).slice(11)
  const [hours, minutes] = time.split(':').map(Number)
  return hours * 60 + minutes
}

export function localDayBoundary(day: string, timezone: string) {
  try { return utcFromLocal(day + 'T00:00', timezone) }
  catch {
    // В некоторых поясах переход на летнее время пропускает местную полночь.
    for (let hour = 1; hour <= 3; hour++) {
      try { return utcFromLocal(day + 'T0' + hour + ':00', timezone) } catch { /* следующий час */ }
    }
    return localDayBoundary(addDays(day, 1), timezone)
  }
}
