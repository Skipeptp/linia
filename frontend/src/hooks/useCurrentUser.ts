import { useQuery } from '@tanstack/react-query'
import { getMe, meKey } from '../lib/auth'

export function useCurrentUser() {
  return useQuery({ queryKey: meKey, queryFn: getMe })
}
