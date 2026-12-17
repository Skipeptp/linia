import { useQuery } from '@tanstack/react-query'
import { Link, useOutletContext, useParams } from 'react-router-dom'
import { Board } from '../components/board/Board'
import { LessonChat } from '../components/chat/LessonChat'
import { ErrorMessage, Page } from '../components/ui/Page'
import { api } from '../lib/api'
import type { Snapshot } from '../types/board'
import type { User } from '../types/user'

export default function Materials() {
  const { lessonId } = useParams()
  const user = useOutletContext<User>()
  const query = useQuery({ queryKey: ['materials', lessonId], queryFn: () => api<Snapshot>('/lessons/' + lessonId + '/board') })
  return <Page title="Материалы занятия" actions={<Link className="btn" to="/schedule">В расписание</Link>}>
    <ErrorMessage error={query.error} />
    {query.isPending && <p aria-busy="true">Загрузка материалов…</p>}
    {query.data && <div className="classroom">
      <Board state={query.data} />
      <LessonChat messages={query.data.chat} participants={query.data.participants} timezone={user.timezone} userId={user.id} />
    </div>}
  </Page>
}
