export type NotificationItem = { id: number; kind: string; text: string; url: string; read: boolean; created_at: string }
export type Inbox = { items: NotificationItem[]; unread: number; next_before: number | null }
export type UserEvent =
  | { type: 'ready' | 'schedule.changed' }
  | { type: 'notification'; item: NotificationItem }
  | { type: 'direct.message'; item: { id: number; sender_id: number; recipient_id: number } }
