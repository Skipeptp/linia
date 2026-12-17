import '@testing-library/jest-dom/vitest'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { Calendar } from '../components/schedule/Calendar'
import { addDays, dateKey, localInput, monday, utcFromLocal } from '../lib/dates'
import type { Slot } from '../types/lesson'

afterEach(cleanup)

describe('календарь', () => {
  it('переводит время профиля в UTC и строит неделю через границу месяца', () => {
    const time = utcFromLocal('2026-12-16T15:00', 'Europe/Moscow')
    expect(time).toBe('2026-12-16T12:00:00.000Z')
    expect(localInput(time, 'Asia/Yekaterinburg')).toBe('2026-12-16T17:00')
    expect(dateKey('2027-01-01T22:00:00Z', 'Europe/Moscow')).toBe('2027-01-02')
    expect(monday('2027-01-01')).toBe('2026-12-28')
    expect(addDays('2026-12-28', 6)).toBe('2027-01-03')
  })

  it('показывает время, сегодняшний столбец и открывает карточку слота', async () => {
    const open = vi.fn()
    const onDay = vi.fn()
    const day = '2026-12-16'
    const slot: Slot = { id: 1, tutor_id: 2, tutor_name: 'Елена', topic: 'Дроби',
      start: day + 'T12:00:00Z', end: day + 'T13:00:00Z', lesson: null }
    render(<Calendar days={[day]} slots={[slot]} today={day} time={Date.parse(day + 'T12:30:00Z')}
      zone="Europe/Moscow" open={open} onDay={onDay} />)
    const user = userEvent.setup()
    expect(screen.getByText('15:00–16:00')).toBeVisible()
    expect(screen.getByLabelText('Текущее время')).toBeVisible()
    await user.click(screen.getByRole('button', { name: /Дроби/ }))
    expect(open).toHaveBeenCalledWith(slot)
    await user.click(screen.getByRole('button', { name: /16 декабря/i }))
    expect(onDay).toHaveBeenCalledWith(day)
  })
})
