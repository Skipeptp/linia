import { useMutation, useQueryClient } from '@tanstack/react-query'
import { meKey, register, signIn, signOut } from '../lib/auth'

export function useAuth(create: boolean) {
  const client = useQueryClient()
  const submit = useMutation({
    mutationFn: create ? register : signIn,
    onSuccess: user => {
      client.clear()
      client.setQueryData(meKey, user)
    },
  })
  const logout = useMutation({
    mutationFn: signOut,
    onSuccess: () => { client.clear() },
  })
  return { submit, logout }
}
