import { api, json } from './api'
import type { User } from '../types/user'

export const meKey = ['me'] as const
export const getMe = () => api<User>('/users/me')
export const signIn = (data: Record<string, FormDataEntryValue>) => api<User>('/auth/login', json('POST', data))
export const register = (data: Record<string, FormDataEntryValue>) => api<User>('/auth/register', json('POST', data))
export const signOut = () => api<void>('/auth/logout', json('POST'))
