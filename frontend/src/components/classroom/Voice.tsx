import { useEffect, useRef, useState } from 'react'
import type { Participant } from '../../types/board'
import { Avatar } from '../ui/Avatar'
import { useSpeaking, type useVoice } from './useVoice'

const statusLabels = {
  waiting: 'Ожидание соединения', new: 'Ожидание собеседника', connecting: 'Подключение голоса…',
  connected: 'Голосовая связь установлена', disconnected: 'Голосовая связь прервана',
  failed: 'Голос недоступен', closed: 'Голос отключён',
}

export function Voice({ participants, userId, disabled, voice }: {
  participants: Participant[]; userId: number; disabled: boolean; voice: ReturnType<typeof useVoice>
}) {
  const audio = useRef<HTMLAudioElement>(null)
  const [blocked, setBlocked] = useState(false)
  const localSpeaking = useSpeaking(voice.stream, voice.mic)
  const remoteSpeaking = useSpeaking(voice.remote, voice.remoteMic)
  useEffect(() => {
    if (!audio.current) return
    audio.current.srcObject = voice.remote
    if (voice.remote) void audio.current.play().then(() => setBlocked(false), () => setBlocked(true))
    else setBlocked(false)
  }, [voice.remote])
  return <section className="panel stack" aria-label="Голосовая связь">
    <div className="row wrap between">
      <strong role="status">{statusLabels[voice.status]}</strong>
      <div className="row wrap">
        <button className="btn" aria-pressed={voice.mic} disabled={disabled}
          onClick={() => { void voice.toggleMic() }}>{voice.mic ? 'Выключить микрофон' : 'Включить микрофон'}</button>
        {(voice.status === 'disconnected' || voice.status === 'failed') && <button className="btn" disabled={disabled}
          onClick={voice.retry}>Повторить подключение</button>}
        {blocked && <button className="btn" onClick={() => { void audio.current?.play().then(() => setBlocked(false), () => setBlocked(true)) }}>Включить звук</button>}
      </div>
    </div>
    <div className="row wrap">{participants.map(person => {
      const own = person.id === userId
      const talking = own ? localSpeaking : remoteSpeaking
      const enabled = own ? voice.mic : voice.remoteMic
      return <div key={person.id} className={'voice-person row' + (talking ? ' speaking' : '')}>
        <Avatar name={person.name} src={person.avatar_url} />
        <span><strong>{person.name}{own && ' (вы)'}</strong><small>{talking ? 'Говорит' : enabled ? 'Микрофон включён' : 'Микрофон выключен'}</small></span>
      </div>
    })}</div>
    {voice.error && <p className="error" role="alert">{voice.error}</p>}
    <audio ref={audio} autoPlay />
  </section>
}
