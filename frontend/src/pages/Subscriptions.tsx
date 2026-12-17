import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useOutletContext } from 'react-router-dom'
import { ErrorMessage, Page } from '../components/ui/Page'
import { Modal } from '../components/ui/Modal'
import { api, json } from '../lib/api'
import type { User } from '../types/user'

type Package = { id: number; tutor_id: number; tutor_name: string; title: string; lessons: number; price: number }
type Balance = { tutor_id: number; student_id: number; name: string; balance: number }
type PurchaseResult = { payment_id: number; balance: number }
const rubles = new Intl.NumberFormat('ru-RU', { style: 'currency', currency: 'RUB', maximumFractionDigits: 0 })

export default function Subscriptions() {
  const user = useOutletContext<User>()
  const tutor = user.role === 'tutor'
  const [creating, setCreating] = useState(false)
  const [buying, setBuying] = useState<{ item: Package; request_id: string } | null>(null)
  const [notice, setNotice] = useState('')
  const client = useQueryClient()
  const query = useQuery({ queryKey: ['subscriptions'], queryFn: () => api<{ items: Package[]; balances: Balance[] }>('/subscriptions') })
  const create = useMutation({
    mutationFn: (data: { title: string; lessons: number; price: number }) => api<Package>('/subscriptions', json('POST', data)),
    onSuccess: () => { setCreating(false); client.invalidateQueries({ queryKey: ['subscriptions'] }) },
  })
  const purchase = useMutation({
    mutationFn: ({ item, request_id }: NonNullable<typeof buying>) => api<PurchaseResult>('/payments/mock',
      json('POST', { subscription_id: item.id, request_id })),
    onSuccess: result => {
      setNotice('Покупка проведена. Остаток уроков: ' + result.balance)
      setBuying(null)
      client.invalidateQueries({ queryKey: ['subscriptions'] })
      client.invalidateQueries({ queryKey: ['connections'] })
    },
  })
  return <Page title="Абонементы" description={tutor ? 'Пакеты занятий и остатки учеников.' : 'Пакеты занятий и остатки у ваших репетиторов.'}
    actions={tutor && <button className="btn primary" onClick={() => { create.reset(); setCreating(true) }}>Новый пакет</button>}>
    <div className="stack">
      <ErrorMessage error={query.error} />
      {notice && <p className="panel" role="status">{notice}</p>}
      <section className="panel stack">
        <h2>Остатки занятий</h2>
        {query.isPending && <p>Загрузка…</p>}
        {query.data?.balances.length === 0 && <p className="hint">Связей пока нет</p>}
        {query.data?.balances.map(balance => <div className="row between" key={balance.tutor_id + ':' + balance.student_id}>
          <span>{balance.name}</span><strong>{balance.balance}</strong>
        </div>)}
      </section>
      <h2>Пакеты</h2>
      {query.data?.items.length === 0 && <p className="panel hint">Пакетов пока нет</p>}
      <div className="cols">{query.data?.items.map(item => <article className="panel stack" key={item.id}>
        <h3>{item.title}</h3>
        {!tutor && <p className="hint">{item.tutor_name}</p>}
        <p>Занятий: <strong>{item.lessons}</strong></p><p><strong>{rubles.format(item.price)}</strong></p>
        {!tutor && <button className="btn primary" onClick={() => { purchase.reset(); setBuying({ item, request_id: crypto.randomUUID() }) }}>Купить пакет</button>}
      </article>)}</div>
    </div>
    {creating && <Modal title="Новый пакет занятий" close={() => setCreating(false)}>
      <form className="form" onSubmit={event => {
        event.preventDefault()
        const data = new FormData(event.currentTarget)
        create.mutate({ title: String(data.get('title')), lessons: Number(data.get('lessons')), price: Number(data.get('price')) })
      }}>
        <ErrorMessage error={create.error} />
        <label>Название<input name="title" maxLength={160} required /></label>
        <label>Количество уроков<input name="lessons" type="number" min={1} max={100} required /></label>
        <label>Цена в рублях<input name="price" type="number" min={1} max={10000000} required /></label>
        <button className="btn primary" disabled={create.isPending}>Создать пакет</button>
      </form>
    </Modal>}
    {buying && <Modal title={buying.item.title} close={() => { if (!purchase.isPending) setBuying(null) }}>
      <p>{buying.item.tutor_name} · {rubles.format(buying.item.price)}</p>
      <p className="hint">Демонстрационная оплата</p>
      <ErrorMessage error={purchase.error} />
      <button className="btn primary" disabled={purchase.isPending} onClick={() => purchase.mutate(buying)}>Подтвердить покупку</button>
    </Modal>}
  </Page>
}
