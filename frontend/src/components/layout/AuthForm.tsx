import { Link, Navigate, useLocation, useNavigate } from 'react-router-dom'
import { useAuth } from '../../hooks/useAuth'
import { useCurrentUser } from '../../hooks/useCurrentUser'
import { Logo, ThemeButton } from './Layout'
import { ErrorMessage, FieldError } from '../ui/Page'

export function AuthForm({ create }: { create: boolean }) {
  const navigate = useNavigate()
  const location = useLocation()
  const { data: user } = useCurrentUser()
  const { submit } = useAuth(create)
  const next = typeof location.state?.next === 'string' && location.state.next.startsWith('/') &&
    !location.state.next.startsWith('//') ? location.state.next : '/'
  if (user) return <Navigate replace to={next} />
  return <div className="auth-screen">
    <aside className="auth-brand"><Logo /><h1>Занятия с репетитором</h1><p>Расписание, уроки и домашние задания</p></aside>
    <main className="auth-form">
      <div className="row between"><h1>{create ? 'Регистрация' : 'Вход в кабинет'}</h1><ThemeButton /></div>
      <form className="form" onSubmit={event => {
        event.preventDefault()
        submit.mutate(Object.fromEntries(new FormData(event.currentTarget)), {
          onSuccess: () => navigate(next, { replace: true }),
        })
      }}>
        <ErrorMessage error={submit.error} />
        {create && <>
          <div className="cols">
            <label>Имя<input name="first_name" autoComplete="given-name" maxLength={80} required />
              <FieldError error={submit.error} name="first_name" /></label>
            <label>Фамилия<input name="last_name" autoComplete="family-name" maxLength={80} required />
              <FieldError error={submit.error} name="last_name" /></label>
          </div>
          <label>Роль<select name="role"><option value="student">Ученик</option><option value="tutor">Репетитор</option></select></label>
        </>}
        <label>Email<input name="email" type="email" autoComplete="email" maxLength={254} required />
          <FieldError error={submit.error} name="email" /></label>
        <label>Пароль<input name="password" type="password" autoComplete={create ? 'new-password' : 'current-password'}
          minLength={create ? 8 : 1} maxLength={128} required />
          <FieldError error={submit.error} name="password" /></label>
        <button className="btn primary" disabled={submit.isPending}>
          {submit.isPending ? 'Подождите…' : create ? 'Создать аккаунт' : 'Войти'}
        </button>
      </form>
      {create ? <p>Уже есть аккаунт? <Link to="/login">Войти</Link></p> : <p>Впервые в «линии»? <Link to="/register">Зарегистрироваться</Link></p>}
    </main>
  </div>
}
