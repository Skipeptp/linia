import { useMutation, useQueryClient } from '@tanstack/react-query'
import { api, json } from '../../lib/api'
import { dateTimeLabel } from '../../lib/dates'
import type { Homework } from '../../types/api'
import type { FileInfo } from '../../types/board'
import type { User } from '../../types/user'
import { ErrorMessage } from '../ui/Page'

export function FileLinks({ files }: { files: FileInfo[] }) {
  return files.length ? <ul className="file-list">{files.map(file => <li key={file.id}><a href={file.url}>{file.name}</a></li>)}</ul> : null
}

export function HomeworkCard({ item, user }: { item: Homework; user: User }) {
  const client = useQueryClient()
  const tutor = user.role === 'tutor'
  const answer = item.submission
  const reviewed = answer && answer.passed !== null
  const mutation = useMutation({
    mutationFn: (init: RequestInit) => api<Homework>('/homeworks/' + item.id + (tutor ? '/review' : '/submission'), init),
    onSuccess: () => client.invalidateQueries({ queryKey: ['homeworks'] }),
  })
  return <article className="panel stack">
    <div className="row between wrap"><h2>{item.title}</h2><span className="badge">
      {reviewed ? answer.passed ? 'Выполнено' : 'Не выполнено' : answer ? 'На проверке' : 'Ожидает ответа'}
    </span></div>
    {tutor && <p>{item.student_name}</p>}
    <p className="hint">Срок {dateTimeLabel(item.due_at, user.timezone)}</p>
    <p className="preserve-lines">{item.text}</p><FileLinks files={item.files} />
    {answer && <div className="stack">
      <h3>Ответ ученика</h3><p className="hint">{dateTimeLabel(answer.submitted_at, user.timezone)}</p>
      {answer.text && <p className="preserve-lines">{answer.text}</p>}
      <FileLinks files={answer.files} />
      {reviewed && <div className="stack"><h3>Оценка {answer.grade}</h3><p>{answer.comment}</p></div>}
    </div>}
    <ErrorMessage error={mutation.error} />
    {!tutor && !reviewed && <form className="form" onSubmit={event => {
      event.preventDefault()
      const form = event.currentTarget
      mutation.mutate({ method: 'POST', body: new FormData(form) }, { onSuccess: () => form.reset() })
    }}>
      <label>{answer ? 'Новый ответ' : 'Ответ'}<textarea name="text" maxLength={6000} /></label>
      <label>Файлы ответа<input name="files" type="file" multiple accept="image/png,image/jpeg,image/webp,application/pdf" /></label>
      <button className="btn primary" disabled={mutation.isPending}>{answer ? 'Заменить ответ' : 'Отправить ответ'}</button>
    </form>}
    {tutor && answer && <form className="form" onSubmit={event => {
      event.preventDefault()
      const data = new FormData(event.currentTarget)
      mutation.mutate(json('POST', { passed: data.get('passed') === 'true',
        grade: Number(data.get('grade')), comment: data.get('comment') }))
    }}>
      <label>Результат<select name="passed" defaultValue={String(answer.passed ?? true)}>
        <option value="true">Выполнено</option><option value="false">Не выполнено</option></select></label>
      <label>Оценка<input name="grade" type="number" min={1} max={5} defaultValue={answer.grade ?? 5} required /></label>
      <label>Комментарий<textarea name="comment" maxLength={2000} defaultValue={answer.comment ?? ''} /></label>
      <button className="btn primary" disabled={mutation.isPending}>Сохранить проверку</button>
    </form>}
  </article>
}
