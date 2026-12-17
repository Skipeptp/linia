import { useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { api, json } from '../../lib/api'
import type { Element, FileInfo, Material } from '../../types/board'
import { boardInk } from '../board/drawing'
import { ErrorMessage } from '../ui/Page'

export function Attachments({ lessonId, tutor, disabled, insert }: {
  lessonId: number; tutor: boolean; disabled: boolean; insert: (element: Element) => boolean
}) {
  const [file, setFile] = useState<FileInfo | null>(null)
  const [page, setPage] = useState(1)
  const [show, setShow] = useState(false)
  const [chosen, setChosen] = useState<Material | null>(null)
  const library = useQuery({ queryKey: ['library'], queryFn: () => api<{ items: Material[] }>('/materials'), enabled: tutor && show })
  function add(data: Partial<Element>) {
    return insert({ id: crypto.randomUUID(), kind: 'image', points: [[.15, .12], [.45, .5]], width: 4, color: boardInk(), ...data })
  }
  const upload = useMutation({
    mutationFn: (body: FormData) => api<FileInfo>('/lessons/' + lessonId + '/files', { method: 'POST', body }),
    onSuccess: value => {
      setPage(1)
      if (value.pages || !add({ file_id: value.id })) setFile(value)
    },
  })
  const share = useMutation({
    mutationFn: ({ material, pdfPage }: { material: Material; pdfPage?: number }) =>
      api<{ kind: 'image' | 'text'; file_id: number | null; text: string | null }>(
        '/lessons/' + lessonId + '/materials/' + material.id, json('POST', { page: pdfPage ?? null })),
    onSuccess: (value, { pdfPage }) => {
      if (value.kind === 'text') add({ kind: 'text', points: [[.15, .12]], text: value.text ?? '', width: 20 })
      else add({ file_id: value.file_id!, page: pdfPage })
      setChosen(null)
    },
  })
  return <section className="panel stack">
    <h2>Файлы на доске</h2>
    <label>Добавить изображение или PDF<input type="file" accept="image/png,image/jpeg,image/webp,application/pdf"
      disabled={disabled || upload.isPending} onChange={event => {
        const selected = event.target.files?.[0]
        if (selected) {
          const data = new FormData()
          data.set('file', selected)
          upload.mutate(data)
          event.target.value = ''
        }
      }} /></label>
    <ErrorMessage error={upload.error} />
    {file && <form className="form" onSubmit={event => {
      event.preventDefault()
      if (add({ file_id: file.id, page: file.pages ? page : undefined })) setFile(null)
    }}>
      {file.pages && <label>Страница PDF <input type="number" min={1} max={file.pages} value={page}
        onChange={event => setPage(Number(event.target.value))} required /></label>}
      <button className="btn" disabled={disabled}>Вставить «{file.name}»</button>
    </form>}
    {tutor && <button className="btn" aria-expanded={show} onClick={() => setShow(!show)}>База знаний</button>}
    {show && <>
      <ErrorMessage error={library.error || share.error} />
      {library.isPending && <p>Загрузка…</p>}
      {library.data?.items.length === 0 && <p className="hint">Материалов пока нет</p>}
      {library.data?.items.map(material => <div className="row between wrap" key={material.id}>
        <span>{material.title}</span><button className="btn" disabled={disabled || share.isPending} onClick={() => {
          if (material.file?.pages) { setPage(1); setChosen(material) }
          else share.mutate({ material })
        }}>Вставить</button>
      </div>)}
      {chosen?.file?.pages && <form className="form" onSubmit={event => {
        event.preventDefault()
        share.mutate({ material: chosen, pdfPage: page })
      }}><label>Страница «{chosen.title}»<input type="number" min={1} max={chosen.file.pages} value={page}
        onChange={event => setPage(Number(event.target.value))} required /></label>
        <button className="btn primary" disabled={disabled || share.isPending}>Вставить страницу</button></form>}
    </>}
  </section>
}
