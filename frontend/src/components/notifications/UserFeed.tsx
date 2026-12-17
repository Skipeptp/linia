import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api } from '../../lib/api'
import { useChannel } from '../../lib/websocket'
import type { Inbox, UserEvent } from '../../types/notification'
import { Icon } from '../ui/Icon'

export function UserFeed() {
  const client = useQueryClient()
  const inbox = useQuery({ queryKey: ['notifications'], queryFn: () => api<Inbox>('/notifications') })
  useChannel<UserEvent>('/ws/user', event => {
    const keys = event.type === 'ready'
      ? ['notifications', 'calendar', 'connections', 'homeworks', 'subscriptions', 'dialogs', 'direct', 'history']
      : event.type === 'schedule.changed' ? ['calendar', 'history', 'connections', 'subscriptions', 'analytics']
        : event.type === 'direct.message' ? ['dialogs', 'direct']
          : ['notifications', 'homeworks', 'connections']
    keys.forEach(key => { void client.invalidateQueries({ queryKey: [key] }) })
  })
  const unread = inbox.data?.unread ?? 0
  return <Link className="btn icon" to="/notifications" aria-label={'Уведомления, непрочитанных: ' + unread}>
    <Icon name="bell" />{unread > 0 && <span className="badge">{unread}</span>}
  </Link>
}
