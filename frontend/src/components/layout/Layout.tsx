import { Link, Navigate, NavLink, Outlet, useLocation } from 'react-router-dom'
import { roles } from '../../i18n/ru'
import { useTheme } from '../../hooks/useTheme'
import { useCurrentUser } from '../../hooks/useCurrentUser'
import { ApiError } from '../../lib/api'
import { Avatar } from '../ui/Avatar'
import { UserFeed } from "../notifications/UserFeed"
import { Icon, type IconName } from '../ui/Icon'
import { ErrorMessage } from '../ui/Page'

export function Logo() {
  return <Link to="/" aria-label="линия. — главная" className="logo"><span className="word">линия</span><span>.</span></Link>
}

export function ThemeButton() {
  const { theme, toggle } = useTheme()
  return <button className="btn icon" onClick={toggle} aria-label={theme === 'dark' ? 'Светлая тема' : 'Тёмная тема'}>
    <Icon name={theme === 'dark' ? 'sun' : 'moon'} />
  </button>
}

export default function Layout() {
  const { data: user, isPending, error, refetch } = useCurrentUser()
  const { pathname } = useLocation()
  if (isPending) return <main className="workspace" aria-busy="true">Загрузка…</main>
  if (error instanceof ApiError && error.status === 401) return <Navigate to="/login" replace state={{ next: pathname }} />
  if (!user) return <main className="workspace stack"><ErrorMessage error={error} />
    <button className="btn" onClick={() => refetch()}>Повторить запрос</button></main>
  const links: { to: string; label: string; icon: IconName }[] = [
    { to: "/schedule", label: "Расписание", icon: "calendar" },
    { to: "/connections", label: user.role === "tutor" ? "Мои ученики" : "Мои репетиторы", icon: "users" },
    { to: "/history", label: "История", icon: "clock" },
    ...(user.role === "tutor" ? [{ to: "/library", label: "База знаний", icon: "book" as const }] : []),
    { to: "/homeworks", label: "Домашние задания", icon: "file" },
    { to: "/subscriptions", label: "Абонементы", icon: "card" },
    { to: "/chat", label: "Личная переписка", icon: "chat" },
    { to: "/notifications", label: "Уведомления", icon: "bell" },
    { to: "/analytics", label: "Аналитика", icon: "chart" },
    { to: '/profile', label: 'Профиль', icon: 'user' },
  ]
  const name = user.first_name + ' ' + user.last_name
  const current = links.find(link => pathname.startsWith(link.to))?.label ?? 'Кабинет'
  return <div className="shell">
    <aside className="sidebar">
      <Logo />
      <nav className="nav" aria-label="Разделы кабинета">{links.map(link =>
        <NavLink key={link.to} to={link.to} title={link.label} aria-label={link.label}>
          <Icon name={link.icon} /><span className="label">{link.label}</span>
        </NavLink>,
      )}</nav>
      <Link to="/profile" className="account" title={name} aria-label="Мой профиль">
        <Avatar name={name} src={user.avatar_url} />
        <span className="label"><strong>{name}</strong><small>{roles[user.role]}</small></span>
      </Link>
    </aside>
    <div>
      <header className="topbar"><span className="crumb">Кабинет / <strong>{current}</strong></span>
        <div className="row"><UserFeed key={user.id} /><ThemeButton /></div>
      </header>
      <main className="workspace"><Outlet context={user} /></main>
    </div>
  </div>
}
