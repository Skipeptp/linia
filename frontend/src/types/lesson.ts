export type LessonStatus = 'planned' | 'in_progress' | 'completed' | 'cancelled'
export type Lesson = {
  id: number
  slot_id: number
  tutor_id: number
  student_id: number | null
  tutor_name: string
  student_name: string | null
  start: string
  end: string
  topic: string
  status: LessonStatus
  entry_at: string
  can_enter: boolean
}
export type Slot = {
  id: number
  tutor_id: number
  tutor_name: string
  start: string
  end: string
  topic: string
  lesson: Lesson | null
}
export type CalendarData = { server_time: string; items: Slot[] }
export type Completion = { lesson: Lesson; debited: boolean; balance: number }
