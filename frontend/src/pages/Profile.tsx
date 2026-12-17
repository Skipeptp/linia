import { useState, type FormEvent } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useNavigate, useOutletContext } from 'react-router-dom'
import { Avatar } from '../components/ui/Avatar'
import { ErrorMessage, FieldError, Page } from '../components/ui/Page'
import { subjects } from '../config/subjects'
import { useAuth } from '../hooks/useAuth'
import { api, json } from '../lib/api'
import { meKey } from '../lib/auth'
import type { User } from '../types/user'

export default function Profile() {
  const user = useOutletContext<User>()
  const client = useQueryClient()
  const navigate = useNavigate()
  const { logout } = useAuth(false)
  const [notice, setNotice] = useState('')
  const [avatarVersion, setAvatarVersion] = useState(0)
  const save = useMutation({
    mutationFn: (data: unknown) => api<User>('/users/me', json('PATCH', data)),
    onSuccess: value => { client.setQueryData(meKey, value); setNotice('Профиль сохранён') },
  })
  const upload = useMutation({
    mutationFn: (body: FormData) => api<User>('/users/me/avatar', { method: 'POST', body }),
    onSuccess: value => { client.setQueryData(meKey, value); setAvatarVersion(Date.now()); setNotice('Аватар сохранён') },
  })
  const password = useMutation({
    mutationFn: (body: FormData) => api<void>('/auth/password', json('POST', Object.fromEntries(body))),
    onSuccess: () => setNotice('Пароль изменён'),
  })
  const connect = useMutation({
    mutationFn: (body: FormData) => api('/users/link', json('POST', Object.fromEntries(body))),
    onSuccess: () => { client.invalidateQueries({ queryKey: ['connections'] }); setNotice('Связь добавлена') },
  })
  function update(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const { subjects: _, ...data } = Object.fromEntries(new FormData(event.currentTarget))
    if (user.role === 'tutor') save.mutate({ ...data, subjects: new FormData(event.currentTarget).getAll('subjects') })
    else save.mutate({ ...data, grade: data.grade ? Number(data.grade) : null })
  }
  async function copyCode() {
    try { await navigator.clipboard.writeText(user.code); setNotice('Код скопирован') }
    catch { setNotice('Выделите код и скопируйте вручную') }
  }
  const timezones = [...new Set([user.timezone, 'Europe/Moscow', 'UTC', ...(Intl.supportedValuesOf?.('timeZone') ?? [])])]
  return <Page title="Профиль" actions={<button className="btn" disabled={logout.isPending} onClick={() =>
    logout.mutate(undefined, { onSuccess: () => navigate('/login', { replace: true }) })}>Выйти</button>}>
    <ErrorMessage error={logout.error} />
    <div className="cols">
      <section className="panel stack">
        <h2>Личные данные</h2>
        <form className="form" onSubmit={update}>
          <ErrorMessage error={save.error} />
          <label>Имя<input name="first_name" defaultValue={user.first_name} maxLength={80} required /><FieldError error={save.error} name="first_name" /></label>
          <label>Фамилия<input name="last_name" defaultValue={user.last_name} maxLength={80} required /><FieldError error={save.error} name="last_name" /></label>
          <label>Email<input name="email" type="email" defaultValue={user.email} required /><FieldError error={save.error} name="email" /></label>
          <label>Часовой пояс<input name="timezone" list="timezones" defaultValue={user.timezone} required />
            <datalist id="timezones">{timezones.map(zone => <option key={zone} value={zone} />)}</datalist>
            <FieldError error={save.error} name="timezone" />
          </label>
          {user.role === 'tutor' ? <>
            <fieldset><legend>Предметы</legend><div className="row wrap">
              {subjects.map(subject => <label key={subject} className="row"><input type="checkbox" name="subjects" value={subject}
                defaultChecked={user.subjects.includes(subject)} />{subject}</label>)}
            </div></fieldset>
            <label>О себе<textarea name="bio" defaultValue={user.bio} maxLength={1000} /></label>
          </> : <label>Класс<input name="grade" type="number" min={1} max={11} defaultValue={user.grade ?? ''} /></label>}
          <button className="btn primary" disabled={save.isPending}>Сохранить профиль</button>
        </form>
      </section>
      <div className="stack">
        <section className="panel stack">
          <h2>Аватар</h2>
          <div className="row"><Avatar name={user.first_name + ' ' + user.last_name}
            src={user.avatar_url ? user.avatar_url + '?v=' + avatarVersion : null} />
            <label>Выбрать изображение<input type="file" accept="image/png,image/jpeg,image/webp" disabled={upload.isPending}
              onChange={event => {
                const file = event.target.files?.[0]
                if (file) { const data = new FormData(); data.append('file', file); upload.mutate(data) }
              }} /></label></div>
          <ErrorMessage error={upload.error} />
        </section>
        <section className="panel stack">
          <h2>Связь по коду</h2>
          <div className="row wrap"><code className="code" aria-label="Ваш код">{user.code}</code>
            <button type="button" className="btn" onClick={copyCode}>Скопировать код</button></div>
          <form className="form" onSubmit={event => { event.preventDefault(); connect.mutate(new FormData(event.currentTarget)) }}>
            <label>{user.role === 'tutor' ? 'Код ученика' : 'Код репетитора'}
              <input name="code" inputMode="text" autoCapitalize="characters" minLength={8} maxLength={8} required />
              <FieldError error={connect.error} name="code" /></label>
            <ErrorMessage error={connect.error} />
            <button className="btn" disabled={connect.isPending}>Добавить связь</button>
          </form>
        </section>
        <section className="panel stack"><h2>Смена пароля</h2>
          <form className="form" onSubmit={event => {
            event.preventDefault()
            const form = event.currentTarget
            password.mutate(new FormData(form), { onSuccess: () => form.reset() })
          }}>
            <ErrorMessage error={password.error} />
            <label>Текущий пароль<input name="current_password" type="password" autoComplete="current-password" minLength={8} maxLength={128} required /></label>
            <label>Новый пароль<input name="new_password" type="password" autoComplete="new-password" minLength={8} maxLength={128} required /></label>
            <button className="btn" disabled={password.isPending}>Изменить пароль</button>
          </form>
        </section>
      </div>
    </div>
    <span role="status" className={notice ? 'toast' : undefined} onClick={() => setNotice('')}>{notice}</span>
  </Page>
}
