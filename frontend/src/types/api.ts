import type { FileInfo } from './board'
import type { Lesson } from './lesson'

export type Note = { id: number; text: string; created_at: string }
export type Connection = {
  id: number
  user_id: number
  name: string
  grade: number | null
  subjects: string[]
  next_lesson: Lesson | null
  completed: number
  status: 'active' | 'paused'
  balance: number
  notes?: Note[]
}
export type Homework = {
  id: number
  tutor_id: number
  student_id: number
  student_name: string
  title: string
  text: string
  due_at: string
  files: FileInfo[]
  submission: {
    text: string; files: FileInfo[]; submitted_at: string;
    passed: boolean | null; grade: number | null; comment: string | null
  } | null
}
export type List<T> = { items: T[] }
