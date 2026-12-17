import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useOutletContext } from 'react-router-dom'
import { HomeworkCard } from '../components/homework/HomeworkCard'
import { ErrorMessage, Page } from '../components/ui/Page'
import { Modal } from '../components/ui/Modal'
import { api } from '../lib/api'
import { localInput, utcFromLocal } from '../lib/dates'
import type { Connection, Homework, List } from '../types/api'
import type { User } from '../types/user'

export default function Homeworks() {
  const user = useOutletContext<User>()
  const tutor = user.role === 'tutor'
  const [creating, setCreating] = useState(false)
  const [dateError, setDateError] = useState('')
  const client = useQueryClient()
  const query = useQuery({ queryKey: ['homeworks'], queryFn: () => api<List<Homework>>('/homeworks') })
  const students = useQuery({ queryKey: ['connections'], queryFn: () => api<List<Connection>>('/users/connections'), enabled: tutor && creating })
  const create = useMutation({
    mutationFn: (body: FormData) => api<Homework>('/homeworks', { method: 'POST', body }),
    onSuccess: () => { setCreating(false); client.invalidateQueries({ queryKey: ['homeworks'] }) },
  })
  return <Page title="Домашние задания" actions={tutor && <button className="btn primary" onClick={() => {
    setDateError(''); create.reset(); setCreating(true)
  }}>Выдать задание</button>}>
    <ErrorMessage error={query.error} />
    {query.isPending && <p>Загрузка…</p>}
    {query.data?.items.length === 0 && <p className="panel hint">Заданий пока нет</p>}
    <div className="cols">{query.data?.items.map(item => <HomeworkCard key={item.id} item={item} user={user} />)}</div>
    {creating && <Modal title="Новое задание" close={() => setCreating(false)}>
      <form className="form" onSubmit={event => {
        event.preventDefault()
        const data = new FormData(event.currentTarget)
        try {
          data.set('due_at', utcFromLocal(String(data.get('due_at')), user.timezone))
          setDateError('')
          create.mutate(data)
        } catch { setDateError('Выберите существующее местное время') }
      }}>
        <ErrorMessage error={create.error || students.error} />
        {dateError && <p role="alert" className="error">{dateError}</p>}
        <label>Ученик<select name="student_id" required defaultValue=""><option value="" disabled>Выберите ученика</option>
          {students.data?.items.map(student => <option value={student.user_id} key={student.id}>{student.name}</option>)}</select></label>
        <label>Название<input name="title" maxLength={160} required /></label>
        <label>Задание<textarea name="text" maxLength={6000} required /></label>
        <label>Срок<input name="due_at" type="datetime-local" required defaultValue={localInput(Date.now() + 86400000, user.timezone)} /></label>
        <label>Вложения<input name="files" type="file" multiple accept="image/png,image/jpeg,image/webp,application/pdf" /></label>
        <button className="btn primary" disabled={create.isPending || !students.data?.items.length}>Выдать задание</button>
      </form>
    </Modal>}
  </Page>
}
