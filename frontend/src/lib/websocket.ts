import { useEffect, useRef, useState } from 'react'
import { refreshSession } from './api'

export type ChannelStatus = 'connecting' | 'connected' | 'offline' | 'closed' | 'denied'

export function useChannel<T>(path: string | null, onEvent: (event: T, send: (value: unknown) => void) => void) {
  const receive = useRef(onEvent)
  receive.current = onEvent
  const socket = useRef<WebSocket | null>(null)
  const [status, setStatus] = useState<ChannelStatus>('connecting')
  function send(value: unknown) {
    if (socket.current?.readyState !== WebSocket.OPEN) return false
    socket.current.send(JSON.stringify(value))
    return true
  }
  useEffect(() => {
    if (!path) return
    let cancelled = false
    let delay = 400
    let timer: ReturnType<typeof setTimeout> | null = null
    let refreshed = false
    function open() {
      if (cancelled) return
      setStatus('connecting')
      const scheme = location.protocol === 'https:' ? 'wss:' : 'ws:'
      const ws = new WebSocket(scheme + '//' + location.host + path)
      socket.current = ws
      ws.onopen = () => { delay = 400; setStatus('connected') }
      ws.onmessage = event => {
        refreshed = false
        receive.current(JSON.parse(event.data), value => ws.send(JSON.stringify(value)))
      }
      ws.onclose = async event => {
        if (cancelled) return
        if (event.code === 4409) { setStatus('closed'); return }
        if (event.code === 4403) { setStatus('denied'); return }
        if (event.code === 4401) {
          if (refreshed || !await refreshSession().catch(() => false)) { setStatus('denied'); return }
          refreshed = true
        }
        if (cancelled) return
        setStatus('offline')
        timer = setTimeout(open, delay)
        delay = Math.min(delay * 2, 4000)
      }
    }
    open()
    return () => {
      cancelled = true
      if (timer !== null) clearTimeout(timer)
      socket.current?.close()
      socket.current = null
    }
  }, [path])
  return { status, send }
}
