import type { Background, Element, Point } from '../../types/board'

export const WIDTH = 1200
export const HEIGHT = 750
export const boardInk = () => getComputedStyle(document.documentElement).getPropertyValue('--board-ink').trim()
const pixels = ([x, y]: Point): Point => [x * WIDTH, y * HEIGHT]

export function background(ctx: CanvasRenderingContext2D, type: Background, paper: string, grid: string) {
  ctx.fillStyle = paper
  ctx.fillRect(0, 0, WIDTH, HEIGHT)
  ctx.strokeStyle = grid
  ctx.fillStyle = grid
  ctx.lineWidth = 1
  if (type === 'dots') {
    for (let x = 25; x < WIDTH; x += 25)
      for (let y = 25; y < HEIGHT; y += 25) ctx.fillRect(x, y, 2, 2)
  }
  if (type === 'grid' || type === 'lines') {
    ctx.beginPath()
    for (let y = 25; y < HEIGHT; y += 25) { ctx.moveTo(0, y); ctx.lineTo(WIDTH, y) }
    if (type === 'grid') {
      for (let x = 25; x < WIDTH; x += 25) { ctx.moveTo(x, 0); ctx.lineTo(x, HEIGHT) }
    }
    ctx.stroke()
  }
}

export function paint(ctx: CanvasRenderingContext2D, item: Element, image?: HTMLImageElement) {
  const points = item.points.map(pixels)
  const [x, y] = points[0]
  const [u, v] = points.at(-1)!
  ctx.save()
  ctx.strokeStyle = item.color
  ctx.fillStyle = item.color
  ctx.lineJoin = 'round'
  ctx.lineCap = 'round'
  ctx.lineWidth = item.width * (item.kind === 'marker' ? 3 : 1)
  if (item.kind === 'marker') ctx.globalAlpha = .32
  if (item.kind === 'image') {
    if (image?.complete && image.naturalWidth) {
      const areaWidth = Math.abs(u - x), areaHeight = Math.abs(v - y)
      const scale = Math.min(areaWidth / image.naturalWidth, areaHeight / image.naturalHeight)
      const width = image.naturalWidth * scale, height = image.naturalHeight * scale
      ctx.drawImage(image, Math.min(x, u) + (areaWidth - width) / 2, Math.min(y, v) + (areaHeight - height) / 2, width, height)
    }
  } else if (item.kind === 'text') {
    ctx.font = item.width + 'px Arial'
    ctx.textBaseline = 'top'
    item.text?.split('\n').forEach((line, index) => ctx.fillText(line, x, y + index * item.width * 1.2, Math.max(1, WIDTH - x)))
  } else if (item.kind === 'rect') {
    ctx.strokeRect(x, y, u - x, v - y)
  } else if (item.kind === 'circle') {
    ctx.beginPath()
    const radius = Math.max(1, Math.min(Math.abs(u - x), Math.abs(v - y)) / 2)
    ctx.arc((x + u) / 2, (y + v) / 2, radius, 0, Math.PI * 2)
    ctx.stroke()
  } else {
    ctx.beginPath()
    ctx.moveTo(x, y)
    if (points.length === 1) ctx.lineTo(x + .1, y + .1)
    else points.slice(1).forEach(([px, py]) => ctx.lineTo(px, py))
    if (item.kind === 'arrow') {
      const angle = Math.atan2(v - y, u - x)
      const length = Math.max(15, item.width * 3)
      for (const shift of [-.5, .5]) {
        ctx.moveTo(u, v)
        ctx.lineTo(u - length * Math.cos(angle + shift), v - length * Math.sin(angle + shift))
      }
    }
    ctx.stroke()
  }
  ctx.restore()
}

function distance(point: Point, from: Point, to: Point) {
  const dx = to[0] - from[0], dy = to[1] - from[1]
  const squared = dx * dx + dy * dy
  const t = squared === 0 ? 0 : Math.max(0, Math.min(1, ((point[0] - from[0]) * dx + (point[1] - from[1]) * dy) / squared))
  return Math.hypot(point[0] - from[0] - t * dx, point[1] - from[1] - t * dy)
}

export function findElement(elements: Element[], point: Point, selecting: boolean) {
  const p = pixels(point)
  return [...elements].reverse().find(item => {
    const points = item.points.map(pixels)
    const [x, y] = points[0], [u, v] = points.at(-1)!
    const tolerance = Math.max(12, item.width * (item.kind === 'marker' ? 1.6 : .6))
    if (item.kind === 'image' || item.kind === 'rect' && selecting)
      return p[0] >= Math.min(x, u) - tolerance && p[0] <= Math.max(x, u) + tolerance &&
        p[1] >= Math.min(y, v) - tolerance && p[1] <= Math.max(y, v) + tolerance
    if (item.kind === 'text') {
      const lines = item.text?.split('\n') ?? []
      return p[0] >= x - tolerance && p[0] <= x + Math.max(...lines.map(line => line.length), 1) * item.width * .6 &&
        p[1] >= y - tolerance && p[1] <= y + item.width * 1.2 * lines.length
    }
    if (item.kind === 'circle') {
      const r = Math.min(Math.abs(u - x), Math.abs(v - y)) / 2
      const d = Math.hypot(p[0] - (x + u) / 2, p[1] - (y + v) / 2)
      return selecting ? d <= r + tolerance : Math.abs(d - r) <= tolerance
    }
    if (item.kind === 'rect') {
      const outline: Point[] = [[x, y], [u, y], [u, v], [x, v], [x, y]]
      return outline.slice(1).some((to, i) => distance(p, outline[i], to) < tolerance)
    }
    return points.some((to, i) => distance(p, points[i ? i - 1 : 0], to) <= tolerance)
  })
}

export function fileUrl(item: Element) {
  return '/api/v1/files/' + item.file_id + (item.page ? '?page=' + item.page : '')
}
