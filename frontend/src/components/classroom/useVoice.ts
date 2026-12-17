import { useEffect, useRef, useState } from 'react'
import type { RtcEvent, RtcSignal } from '../../types/board'

type Connection = { id: string; peer: RTCPeerConnection; pending: RTCIceCandidateInit[] }
type Status = RTCPeerConnectionState | 'waiting'

export function useVoice(joined: boolean, tutor: boolean, iceServers: RTCIceServer[], send: (value: unknown) => boolean) {
  const transmit = useRef(send)
  transmit.current = send
  const local = useRef<MediaStream | null>(null)
  const requesting = useRef(false)
  const connection = useRef<Connection | null>(null)
  const receiveQueue = useRef(Promise.resolve())
  const generation = useRef(0)
  const mounted = useRef(true)
  const offerTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const connectTimer = useRef<ReturnType<typeof setTimeout> | null>(null)
  const [remote, setRemote] = useState<MediaStream | null>(null)
  const [stream, setStream] = useState<MediaStream | null>(null)
  const [mic, setMic] = useState(false)
  const [remoteMic, setRemoteMic] = useState(false)
  const [status, setStatus] = useState<Status>('waiting')
  const [error, setError] = useState('')
  function signal(value: RtcSignal, callId?: string) {
    return transmit.current({ type: 'rtc', signal: value, ...(callId ? { call_id: callId } : {}) })
  }
  function stopConnection() {
    if (offerTimer.current) clearTimeout(offerTimer.current)
    offerTimer.current = null
    if (connectTimer.current) clearTimeout(connectTimer.current)
    connectTimer.current = null
    if (connection.current) {
      connection.current.peer.onconnectionstatechange = null
      connection.current.peer.close()
    }
    connection.current = null
    setRemote(null)
  }
  function setup(id: string) {
    stopConnection()
    const peer = new RTCPeerConnection({ iceServers })
    const record = { id, peer, pending: [] }
    connection.current = record
    peer.onicecandidate = event => {
      if (event.candidate && connection.current === record) signal({ candidate: event.candidate.toJSON() }, id)
    }
    peer.ontrack = event => {
      if (event.track.kind === 'audio') setRemote(event.streams[0] ?? new MediaStream([event.track]))
    }
    connectTimer.current = setTimeout(() => {
      if (connection.current !== record || peer.connectionState === 'connected') return
      setStatus('failed')
      setError('Не удалось установить голосовую связь. Проверьте сеть и повторите подключение.')
    }, 12000)
    peer.onconnectionstatechange = () => {
      if (connection.current !== record) return
      setStatus(peer.connectionState)
      if (peer.connectionState === 'connected') {
        if (connectTimer.current) clearTimeout(connectTimer.current)
        setError('')
      }
      if (peer.connectionState === 'failed') setError('Не удалось установить голосовую связь. Повторите подключение.')
    }
    setStatus('connecting')
    return record
  }
  async function attach(peer: RTCPeerConnection) {
    const sender = peer.getTransceivers().find(item => item.receiver.track.kind === 'audio')?.sender
    if (sender) await sender.replaceTrack(local.current?.getAudioTracks()[0] ?? null)
  }
  function micReady() {
    signal({ mic: local.current?.getAudioTracks()[0]?.enabled ?? false })
  }
  async function offer() {
    if (!joined || !mounted.current) return
    const { id, peer } = setup(crypto.randomUUID())
    peer.addTransceiver('audio', { direction: 'sendrecv' })
    await attach(peer)
    const description = await peer.createOffer()
    await peer.setLocalDescription(description)
    if (connection.current?.id !== id) return
    signal({ description }, id)
    micReady()
  }
  function scheduleOffer() {
    if (offerTimer.current) clearTimeout(offerTimer.current)
    offerTimer.current = setTimeout(() => {
      offerTimer.current = null
      offer().catch(() => { if (mounted.current) setError('Не удалось начать голосовое подключение') })
    }, 100)
  }
  function receive(event: RtcEvent) {
    const version = generation.current
    receiveQueue.current = receiveQueue.current.catch(() => undefined).then(async () => {
      if (version !== generation.current || !joined || !mounted.current) return
      const value = event.signal
      if ('ready' in value) {
        if (tutor) scheduleOffer()
        micReady()
        return
      }
      if ('mic' in value) { setRemoteMic(value.mic); return }
      const id = event.call_id
      if (!id) return
      if ('description' in value) {
        if (!tutor && value.description.type === 'offer') {
          const { peer } = setup(id)
          await peer.setRemoteDescription(value.description)
          await attach(peer)
          const answer = await peer.createAnswer()
          await peer.setLocalDescription(answer)
          if (connection.current?.id !== id) return
          signal({ description: answer }, id)
          micReady()
        } else if (tutor && value.description.type === 'answer' && connection.current?.id === id) {
          const record = connection.current
          await record.peer.setRemoteDescription(value.description)
          for (const candidate of record.pending.splice(0)) await record.peer.addIceCandidate(candidate)
        }
      } else if (connection.current?.id === id) {
        if (connection.current.peer.remoteDescription) await connection.current.peer.addIceCandidate(value.candidate)
        else connection.current.pending.push(value.candidate)
      }
    }).catch(() => {
      if (version === generation.current && mounted.current) setError('Голосовая связь прервана. Повторите подключение.')
    })
  }
  useEffect(() => {
    generation.current += 1
    if (joined) {
      if (tutor) scheduleOffer()
      signal({ ready: true })
      micReady()
    } else {
      stopConnection()
      setStatus('waiting')
      setRemoteMic(false)
    }
    return () => { generation.current += 1; stopConnection() }
  // The ICE list comes from the same snapshot that opens the channel.
  }, [joined, tutor])
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
      local.current?.getTracks().forEach(track => track.stop())
      local.current = null
    }
  }, [])
  async function toggleMic() {
    if (requesting.current) return
    requesting.current = true
    try {
      setError('')
      if (!local.current) {
        const version = generation.current
        const input = await navigator.mediaDevices.getUserMedia({ audio: true, video: false })
        if (!mounted.current || version !== generation.current) { input.getTracks().forEach(track => track.stop()); return }
        local.current = input
        setStream(input)
        if (connection.current) await attach(connection.current.peer)
      } else {
        const track = local.current.getAudioTracks()[0]
        track.enabled = !track.enabled
      }
      const enabled = local.current.getAudioTracks()[0].enabled
      setMic(enabled)
      signal({ mic: enabled })
    } catch {
      setError('Микрофон недоступен. Проверьте разрешение браузера и подключение устройства.')
    } finally { requesting.current = false }
  }
  function stopMic() {
    local.current?.getTracks().forEach(track => track.stop())
    local.current = null
    setStream(null)
    setMic(false)
  }
  function retry() {
    setError('')
    if (tutor) scheduleOffer()
    else signal({ ready: true })
  }
  return { receive, mic, remoteMic, remote, stream, status, error, toggleMic, stopMic, retry }
}

export function useSpeaking(stream: MediaStream | null, enabled: boolean) {
  const [speaking, setSpeaking] = useState(false)
  useEffect(() => {
    setSpeaking(false)
    if (!stream || !enabled || !stream.getAudioTracks().length) return
    let context: AudioContext | undefined
    let frame = 0
    try {
      context = new AudioContext()
      void context.resume().catch(() => undefined)
      const analyser = context.createAnalyser()
      analyser.fftSize = 512
      context.createMediaStreamSource(stream).connect(analyser)
      const samples = new Float32Array(analyser.fftSize)
      let last = 0
      const check = () => {
        analyser.getFloatTimeDomainData(samples)
        let power = 0
        for (const sample of samples) power += sample * sample
        const timestamp = performance.now()
        if (power / samples.length > .0004) last = timestamp
        setSpeaking(last > 0 && timestamp - last < 240)
        frame = requestAnimationFrame(check)
      }
      check()
    } catch { setSpeaking(false) }
    return () => { cancelAnimationFrame(frame); void context?.close().catch(() => undefined) }
  }, [stream, enabled])
  return speaking
}
