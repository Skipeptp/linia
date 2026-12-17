import { apiPrefix } from '../config/env'

export class ApiError extends Error {
  constructor(public status: number, message: string, public fields: Record<string, string> = {}) {
    super(message)
  }
}

let refreshing: Promise<boolean> | undefined
export function refreshSession() {
  refreshing ??= fetch(apiPrefix + '/auth/refresh', { method: 'POST' })
    .then(response => response.ok)
    .finally(() => { refreshing = undefined })
  return refreshing
}

export async function apiResponse(path: string, init?: RequestInit): Promise<Response> {
  const request = () => fetch(apiPrefix + path, init)
  let response = await request()
  if (response.status === 401 && !/^\/auth\/(login|register|logout|refresh)$/.test(path)) {
    if (await refreshSession()) response = await request()
  }
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new ApiError(response.status, typeof data.detail === 'string' ? data.detail : 'Не удалось выполнить запрос', data.fields)
  }
  return response
}

export async function api<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await apiResponse(path, init)
  return response.status === 204 ? undefined as T : response.json()
}

export function json(method: string, body?: unknown): RequestInit {
  return { method, headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body) }
}

export function errorText(error: unknown) {
  return error instanceof ApiError ? error.message : 'Не удалось связаться с сервером'
}
