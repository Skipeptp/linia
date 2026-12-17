import type { Background, Kind } from '../types/board'

export type Tool = Exclude<Kind, 'image'> | 'erase' | 'move' | 'pan'
export const tools: { id: Tool; label: string }[] = [
  { id: 'pencil', label: 'Карандаш' }, { id: 'marker', label: 'Маркер' },
  { id: 'erase', label: 'Ластик' }, { id: 'line', label: 'Прямая' },
  { id: 'arrow', label: 'Стрелка' }, { id: 'rect', label: 'Прямоугольник' },
  { id: 'circle', label: 'Окружность' }, { id: 'text', label: 'Текст' },
  { id: 'move', label: 'Выбрать объект' }, { id: 'pan', label: 'Переместить полотно' },
]
export const backgrounds: Record<Background, string> = { blank: 'Чистый', grid: 'Клетка', lines: 'Линейка', dots: 'Точки' }
