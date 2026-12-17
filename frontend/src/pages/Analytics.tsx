import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { ErrorMessage, Page } from '../components/ui/Page'
import { api } from '../lib/api'
import { dayLabel } from '../lib/dates'
import type { List } from '../types/api'

type Activity = { period: string; lessons: number; bookings: number; cancelled: number; hours: number }
const metricLabels = { lessons: 'Проведено', bookings: 'Записи', cancelled: 'Отмены', hours: 'Часы' }
type Metric = keyof typeof metricLabels
const metrics = Object.keys(metricLabels) as Metric[]
const number = new Intl.NumberFormat('ru-RU', { maximumFractionDigits: 2 })

export default function Analytics() {
  const [group, setGroup] = useState<'week' | 'month'>('week')
  const [metric, setMetric] = useState<Metric>('lessons')
  const query = useQuery({ queryKey: ['analytics', group], queryFn: () => api<List<Activity>>('/analytics?group=' + group) })
  const items = query.data?.items ?? []
  const max = Math.max(1, ...items.map(item => item[metric]))
  const x = (index: number) => 38 + index * 75
  const label = (period: string) => dayLabel(period, group === 'month' ? { month: 'short' } : { day: 'numeric', month: 'short' })
  return <Page title="Аналитика" description="Занятия, записи, отмены и часы по периодам.">
    <div className="stack">
      <div className="panel row wrap between">
        <div className="row">
          <button className="btn" aria-pressed={group === 'week'} onClick={() => setGroup('week')}>По неделям</button>
          <button className="btn" aria-pressed={group === 'month'} onClick={() => setGroup('month')}>По месяцам</button>
        </div>
        <label className="row">Показатель <select value={metric} onChange={event => setMetric(event.target.value as Metric)}>
          {metrics.map(key => <option key={key} value={key}>{metricLabels[key]}</option>)}
        </select></label>
      </div>
      <ErrorMessage error={query.error} />
      {query.isPending && <p>Загрузка…</p>}
      {query.data && <>
        <section className="panel stack">
          <h2>{metricLabels[metric]}</h2>
          <svg className="activity-chart" viewBox="0 0 640 224" role="img" aria-label={metricLabels[metric] + ' по периодам'}>
            <title>{metricLabels[metric]} по периодам</title>
            {[32, 72, 112, 152, 192].map(y => <line key={y} x1={12} y1={y} x2={628} y2={y} />)}
            {items.map((item, index) => {
              const height = 152 * item[metric] / max
              return <g key={item.period}>
                <title>{label(item.period)}: {number.format(item[metric])}</title>
                <rect x={x(index)} y={192 - height} width={36} height={height} rx={4} />
                <text x={x(index) + 18} y={Math.max(14, 183 - height)} textAnchor="middle">{number.format(item[metric])}</text>
                <text x={x(index) + 18} y={212} textAnchor="middle">{label(item.period)}</text>
              </g>
            })}
          </svg>
        </section>
        <div className="panel table-scroll"><table>
          <thead><tr><th>Период с</th>{metrics.map(key => <th key={key}>{metricLabels[key]}</th>)}</tr></thead>
          <tbody>{items.map(item => <tr key={item.period}><td>{dayLabel(item.period, { day: 'numeric', month: 'long', year: 'numeric' })}</td>
            {metrics.map(key => <td key={key}>{number.format(item[key])}</td>)}
          </tr>)}</tbody>
        </table></div>
      </>}
    </div>
  </Page>
}
