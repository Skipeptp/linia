import '@testing-library/jest-dom/vitest'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, describe, expect, it, vi } from 'vitest'
import Login from '../pages/Login'
import Register from '../pages/Register'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

function show(element: React.ReactElement) {
  const client = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(<QueryClientProvider client={client}>
    <MemoryRouter initialEntries={['/form']}>
      <Routes><Route path="/form" element={element} /><Route path="/" element={<h1>Кабинет</h1>} /></Routes>
    </MemoryRouter>
  </QueryClientProvider>)
}

function response(body: unknown, status: number) {
  return new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } })
}

describe('формы аккаунта', () => {
  it('передаёт email и пароль и показывает отказ сервера', async () => {
    const fetch = vi.fn(async (path: string) => path.endsWith('/login') ?
      response({ detail: 'Неверный email или пароль' }, 401) : response({}, 401))
    vi.stubGlobal('fetch', fetch)
    show(<Login />)
    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Email'), 'anya@example.com')
    await user.type(screen.getByLabelText('Пароль'), 'invalid')
    await user.click(screen.getByRole('button', { name: 'Войти' }))
    expect(await screen.findByText('Неверный email или пароль')).toBeVisible()
    const request = fetch.mock.calls.find(([path]) => path.endsWith('/login'))
    expect(request?.[0]).toBe('/api/v1/auth/login')
    expect(fetch).toHaveBeenCalledWith('/api/v1/auth/login', expect.objectContaining({
      body: JSON.stringify({ email: 'anya@example.com', password: 'invalid' }),
    }))
  })

  it('регистрирует выбранную роль и открывает кабинет', async () => {
    const fetch = vi.fn(async (path: string) => path.endsWith('/register') ?
      response({ id: 5, role: 'tutor' }, 201) : response({}, 401))
    vi.stubGlobal('fetch', fetch)
    show(<Register />)
    const user = userEvent.setup()
    await user.type(screen.getByLabelText('Имя', { exact: true }), 'Елена')
    await user.type(screen.getByLabelText('Фамилия'), 'Петрова')
    await user.selectOptions(screen.getByLabelText('Роль'), 'tutor')
    await user.type(screen.getByLabelText('Email'), 'teacher@example.com')
    await user.type(screen.getByLabelText('Пароль'), 'Lesson-2026')
    await user.click(screen.getByRole('button', { name: 'Создать аккаунт' }))
    await waitFor(() => expect(fetch).toHaveBeenCalledWith('/api/v1/auth/register', expect.objectContaining({
      body: JSON.stringify({ first_name: 'Елена', last_name: 'Петрова', role: 'tutor',
        email: 'teacher@example.com', password: 'Lesson-2026' }),
    })))
    expect(await screen.findByRole('heading', { name: 'Кабинет' })).toBeVisible()
  })
})
