import { useState } from 'react'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { api, json } from '../../lib/api'
import type { Completion, Lesson } from '../../types/lesson'
import { Modal } from '../ui/Modal'
import { ErrorMessage } from '../ui/Page'

export function CompleteLesson({ id, onComplete, onClose }: {
  id: number; onComplete?: (lesson: Lesson) => void; onClose: () => void
}) {
  const client = useQueryClient()
  const operation = useMutation({
    mutationFn: () => api<Completion>('/lessons/' + id + '/complete', json('POST')),
    onSuccess: ({ lesson }) => {
      onComplete?.(lesson)
      for (const key of ['calendar', 'subscriptions', 'history', 'analytics', 'connections']) {
        client.invalidateQueries({ queryKey: [key] })
      }
    },
  })
  return <Modal title={operation.data ? 'Занятие проведено' : 'Завершить занятие?'} close={onClose}>
    <ErrorMessage error={operation.error} />
    {operation.data ? <>
      <p role="status">{operation.data.debited ? 'Списан один урок. Остаток: ' + operation.data.balance : 'Остаток был нулевым. Списание не выполнено.'}</p>
      <Link to={'/lessons/' + id + '/materials'} className="btn primary">Открыть материалы</Link>
    </> : <>
      <p>Доска и переписка сохранятся. При положительном остатке спишется один урок.</p>
      <button className="btn primary" disabled={operation.isPending} onClick={() => operation.mutate()}>Завершить и сохранить</button>
    </>}
  </Modal>
}

export function FinishAction({ lesson }: { lesson: Lesson }) {
  const [confirm, setConfirm] = useState(false)
  const [done, setDone] = useState(lesson.status === 'completed')
  if (done && !confirm) return <Link className="btn" to={'/lessons/' + lesson.id + '/materials'}>Материалы</Link>
  return <>
    <button className="btn primary" onClick={() => setConfirm(true)}>Завершить занятие</button>
    {confirm && <CompleteLesson id={lesson.id} onComplete={() => setDone(true)} onClose={() => setConfirm(false)} />}
  </>
}
