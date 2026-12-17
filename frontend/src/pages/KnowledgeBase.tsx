import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useOutletContext } from 'react-router-dom'
import { ErrorMessage, Page } from '../components/ui/Page'
import { Modal } from '../components/ui/Modal'
import { api } from '../lib/api'
import type { Material } from '../types/board'
import type { User } from '../types/user'

export default function KnowledgeBase() {
  const user = useOutletContext<User>()
  const [search, setSearch] = useState('')
  const [tag, setTag] = useState('')
  const [editing, setEditing] = useState(false)
  const [kind, setKind] = useState<Material['kind']>('file')
  const client = useQueryClient()
  const query = useQuery({ queryKey: ['library', search, tag], enabled: user.role === 'tutor',
    queryFn: () => api<{ items: Material[] }>('/materials?' + new URLSearchParams({ q: search, tag })) })
  const save = useMutation({ mutationFn: (body: FormData) => api('/materials', { method: 'POST', body }),
    onSuccess: () => { setEditing(false); client.invalidateQueries({ queryKey: ['library'] }) } })
  const remove = useMutation({ mutationFn: (id: number) => api('/materials/' + id, { method: 'DELETE' }),
    onSuccess: () => client.invalidateQueries({ queryKey: ['library'] }) })
  if (user.role !== 'tutor') return <Page title="База знаний"><p>База знаний доступна репетитору.</p></Page>
  return <Page title="База знаний" description="Материалы для вставки на доску во время урока."
    actions={<button className="btn primary" onClick={() => { save.reset(); setEditing(true) }}>Добавить материал</button>}>
    <div className="stack">
      <div className="panel row wrap"><label>Поиск<input value={search} onChange={event => setSearch(event.target.value)} /></label>
        <label>Тег<input value={tag} onChange={event => setTag(event.target.value)} /></label></div>
      <ErrorMessage error={query.error || remove.error} />
      {query.isPending && <p>Загрузка…</p>}
      {query.data?.items.length === 0 && <p className="panel hint">Материалов по этому запросу нет</p>}
      <div className="cols">{query.data?.items.map(item => <article className="panel stack" key={item.id}>
        <h2>{item.title}</h2>
        <div className="row wrap">{item.tags.map(value => <button className="btn" key={value} onClick={() => setTag(value)}>{value}</button>)}</div>
        {item.file && <a href={item.file.url}>{item.file.name}</a>}
        {item.kind === 'link' ? <a href={item.text} target="_blank" rel="noreferrer">Открыть ссылку</a> : <p>{item.text}</p>}
        <button className="btn danger" disabled={remove.isPending} onClick={() => remove.mutate(item.id)}>Удалить</button>
      </article>)}</div>
    </div>
    {editing && <Modal title="Новый материал" close={() => setEditing(false)}>
      <form className="form" onSubmit={event => {
        event.preventDefault()
        save.mutate(new FormData(event.currentTarget))
      }}>
        <ErrorMessage error={save.error} />
        <label>Название<input name="title" maxLength={160} required /></label>
        <label>Тип<select name="kind" value={kind} onChange={event => setKind(event.target.value as Material['kind'])}>
          <option value="file">Файл PDF</option><option value="image">Изображение</option>
          <option value="link">Ссылка</option><option value="note">Заметка</option>
        </select></label>
        {kind === 'file' || kind === 'image' ? <label>Файл<input name="file" type="file"
          accept={kind === 'file' ? 'application/pdf' : 'image/png,image/jpeg,image/webp'} required /></label> :
          <label>{kind === 'link' ? 'Ссылка' : 'Текст'}<textarea name="text" maxLength={2000} required /></label>}
        <label>Теги через запятую<input name="tags" maxLength={1000} /></label>
        <button className="btn primary" disabled={save.isPending}>Добавить в базу</button>
      </form>
    </Modal>}
  </Page>
}
