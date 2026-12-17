import { useEffect, useRef, useState, type PointerEvent } from 'react'
import { backgrounds, tools, type Tool } from '../../config/boardTools'
import type { Background, BoardChange, BoardState, Element, Point } from '../../types/board'
import { Modal } from '../ui/Modal'
import { background, boardInk, fileUrl, findElement, HEIGHT, paint, WIDTH } from './drawing'

type Gesture = { start: Point; element: Element; move: boolean } | { x: number; y: number; pan: Point }
const clamp = (value: number) => Math.min(1, Math.max(0, value))

export function Board({ state, change, tutor = false, disabled = false, draft }: {
  state: BoardState; change?: (action: BoardChange) => void; tutor?: boolean; disabled?: boolean; draft?: Element | null
}) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const cache = useRef(new Map<string, HTMLImageElement>())
  const gesture = useRef<Gesture | null>(null)
  const active = useRef<Element | null>(null)
  const [tool, setTool] = useState<Tool>('pencil')
  const [width, setWidth] = useState(4)
  const [color, setColor] = useState(boardInk)
  const [zoom, setZoom] = useState(1)
  const [pan, setPan] = useState<Point>([0, 0])
  const [local, setLocal] = useState<Element | null>(null)
  const [selected, setSelected] = useState<string | null>(null)
  const [textAt, setTextAt] = useState<Point | null>(null)
  const [clear, setClear] = useState(false)
  const [imageRevision, updateImages] = useState(0)
  const selectedItem = state.elements.find(item => item.id === selected)
  function draw(ctx: CanvasRenderingContext2D, pending: Element | null, hasSelection: boolean) {
    const styles = getComputedStyle(document.documentElement)
    background(ctx, state.background, styles.getPropertyValue('--board-paper').trim(), styles.getPropertyValue('--board-grid').trim())
    const elements = [...state.elements.filter(item => item.id !== pending?.id)]
    if (pending) elements.push(pending)
    for (const item of elements) {
      let image
      if (item.kind === 'image') {
        const url = fileUrl(item)
        image = cache.current.get(url)
        if (!image) {
          image = new Image()
          image.onload = () => updateImages(value => value + 1)
          image.onerror = () => { cache.current.delete(url) }
          image.src = url
          cache.current.set(url, image)
        }
      }
      paint(ctx, item, image)
    }
    if (hasSelection && selectedItem?.kind === 'image') {
      const [a, b] = selectedItem.points
      ctx.save()
      ctx.strokeStyle = styles.getPropertyValue('--board-ink').trim()
      ctx.setLineDash([6, 6])
      ctx.strokeRect(a[0] * WIDTH, a[1] * HEIGHT, (b[0] - a[0]) * WIDTH, (b[1] - a[1]) * HEIGHT)
      ctx.restore()
    }
  }
  useEffect(() => {
    const ctx = canvas.current?.getContext('2d')
    if (ctx) draw(ctx, local ?? draft ?? null, true)
  // Repaint when a referenced image finishes loading.
  }, [state, local, selectedItem, imageRevision, draft])

  function point(event: PointerEvent<HTMLCanvasElement>): Point {
    const box = event.currentTarget.getBoundingClientRect()
    return [clamp((event.clientX - box.left) / box.width), clamp((event.clientY - box.top) / box.height)]
  }
  function begin(event: PointerEvent<HTMLCanvasElement>) {
    if (disabled || event.button > 0) return
    const here = point(event)
    if (tool === 'pan' || !change) {
      gesture.current = { x: event.clientX, y: event.clientY, pan }
    } else if (tool === 'erase' || tool === 'move') {
      const hit = findElement(state.elements, here, tool === 'move')
      setSelected(hit?.id ?? null)
      if (!hit) return
      if (tool === 'erase') { change({ action: 'remove', element_id: hit.id }); return }
      gesture.current = { start: here, element: hit, move: true }
    } else if (tool === 'text') {
      setTextAt(here)
      return
    } else {
      const item: Element = { id: crypto.randomUUID(), kind: tool, points: [here], color, width }
      gesture.current = { start: here, element: item, move: false }
      active.current = item
      setLocal(item)
      setSelected(null)
    }
    event.currentTarget.setPointerCapture(event.pointerId)
  }
  function progress(event: PointerEvent<HTMLCanvasElement>) {
    const current = gesture.current
    if (!current) return
    if ('pan' in current) {
      setPan([current.pan[0] + event.clientX - current.x, current.pan[1] + event.clientY - current.y])
      return
    }
    const here = point(event)
    const base = current.element
    let points: Point[]
    if (current.move) {
      const dx = here[0] - current.start[0], dy = here[1] - current.start[1]
      const xs = base.points.map(p => p[0]), ys = base.points.map(p => p[1])
      const offsetX = Math.max(-Math.min(...xs), Math.min(1 - Math.max(...xs), dx))
      const offsetY = Math.max(-Math.min(...ys), Math.min(1 - Math.max(...ys), dy))
      points = base.points.map(([x, y]) => [x + offsetX, y + offsetY])
    } else if (base.kind === 'pencil' || base.kind === 'marker') {
      const previous = active.current?.points ?? base.points
      points = previous.length < 1900 ? [...previous, here] : previous
    } else points = [current.start, here]
    active.current = { ...base, points }
    setLocal(active.current)
  }
  function finish(event: PointerEvent<HTMLCanvasElement>, cancelled = false) {
    const current = gesture.current
    if (!cancelled) progress(event)
    const item = active.current
    gesture.current = null
    active.current = null
    setLocal(null)
    if (cancelled || disabled || !current || 'pan' in current || !item) return
    if (current.move && JSON.stringify(current.element.points) === JSON.stringify(item.points)) return
    change?.({ action: current.move ? 'update' : 'add', element: item })
  }
  function resize(factor: number) {
    if (selectedItem?.kind !== 'image') return
    const [a, b] = selectedItem.points
    const next: Point = [clamp(a[0] + (b[0] - a[0]) * factor), clamp(a[1] + (b[1] - a[1]) * factor)]
    change?.({ action: 'update', element: { ...selectedItem, points: [a, next] } })
  }
  function exportPNG() {
    const output = document.createElement('canvas')
    output.width = WIDTH; output.height = HEIGHT
    const ctx = output.getContext('2d')
    if (!ctx) return
    draw(ctx, null, false)
    const link = document.createElement('a')
    link.href = output.toDataURL('image/png')
    link.download = 'доска.png'
    link.click()
  }
  return <section className="board panel stack" aria-label="Интерактивная доска" onKeyDown={event => {
    if (!change || disabled || !(event.target instanceof HTMLCanvasElement) || (!event.ctrlKey && !event.metaKey)) return
    if (event.code === 'KeyZ' || event.code === 'KeyY') {
      event.preventDefault()
      change({ action: event.shiftKey || event.code === 'KeyY' ? 'redo' : 'undo' })
    }
  }}>
    {change && <div className="row wrap board-tools" aria-label="Инструменты доски">
      {tools.map(value => <button key={value.id} className="btn" type="button" aria-pressed={tool === value.id}
        disabled={disabled} onClick={() => setTool(value.id)}>{value.label}</button>)}
    </div>}
    <div className="row wrap board-tools">
      {change && <>
        <label className="row">Цвет<input type="color" value={color} disabled={disabled} onChange={event => setColor(event.target.value)} /></label>
        <label className="row">Толщина или размер<input type="number" min={1} max={96} className="board-size"
          value={width} disabled={disabled} onChange={event => setWidth(Math.min(96, Math.max(1, Number(event.target.value))))} /></label>
        {tutor && <label className="row">Фон<select value={state.background} disabled={disabled} onChange={event =>
          change({ action: 'background', background: event.target.value as Background })}>
          {Object.entries(backgrounds).map(([id, name]) => <option value={id} key={id}>{name}</option>)}
        </select></label>}
        <button className="btn" disabled={disabled} onClick={() => change({ action: 'undo' })}>Отменить действие</button>
        <button className="btn" disabled={disabled} onClick={() => change({ action: 'redo' })}>Повторить действие</button>
        <button className="btn danger" disabled={disabled} onClick={() => setClear(true)}>Очистить доску</button>
      </>}
      <label className="row">Масштаб<input type="range" min={.5} max={2.5} step={.1} value={zoom}
        onChange={event => setZoom(Number(event.target.value))} /><output>{Math.round(zoom * 100)}%</output></label>
      <button className="btn" onClick={() => { setZoom(1); setPan([0, 0]) }}>Сбросить вид</button>
      <button className="btn" onClick={exportPNG}>Сохранить PNG</button>
      {change && selectedItem?.kind === 'image' && <>
        <button className="btn" disabled={disabled} onClick={() => resize(.8)}>Уменьшить объект</button>
        <button className="btn" disabled={disabled} onClick={() => resize(1.25)}>Увеличить объект</button>
      </>}
    </div>
    <div className="board-viewport">
      <canvas ref={canvas} width={WIDTH} height={HEIGHT} tabIndex={0} aria-label="Полотно доски"
        aria-readonly={!change || disabled} className={'board-canvas' + (tool === 'pan' || !change ? ' pan' : '')}
        style={{ transform: 'translate(' + pan[0] + 'px,' + pan[1] + 'px) scale(' + zoom + ')' }}
        onPointerDown={begin} onPointerMove={progress} onPointerUp={event => finish(event)}
        onPointerCancel={event => finish(event, true)} />
    </div>
    {textAt && change && <Modal title="Добавить текст" close={() => setTextAt(null)}>
      <form className="form" onSubmit={event => {
        event.preventDefault()
        const text = String(new FormData(event.currentTarget).get('text')).trim()
        if (!text) return
        change({ action: 'add', element: { id: crypto.randomUUID(), kind: 'text', points: [textAt], text, width: Math.max(12, width), color } })
        setTextAt(null)
      }}>
        <label>Текст<textarea name="text" maxLength={2000} required /></label>
        <button className="btn primary" disabled={disabled}>Вставить текст</button>
      </form>
    </Modal>}
    {clear && change && <Modal title="Очистить доску?" close={() => setClear(false)}>
      <p>Объекты исчезнут у обоих участников.</p>
      <button className="btn danger" disabled={disabled} onClick={() => { change({ action: 'clear' }); setClear(false) }}>Очистить</button>
    </Modal>}
  </section>
}
