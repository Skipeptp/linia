export type Role = 'tutor' | 'student'
export type User = {
  id: number
  email: string
  role: Role
  code: string
  first_name: string
  last_name: string
  timezone: string
  subjects: string[]
  bio: string
  grade: number | null
  avatar_url: string | null
}
export type Link = { id: number; tutor_id: number; student_id: number; status: 'active' | 'paused' }
