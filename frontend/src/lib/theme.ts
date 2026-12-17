export type Theme = 'light' | 'dark'
export function applyTheme(theme: Theme) {
  document.documentElement.dataset.theme = theme
  localStorage.setItem('linia.theme', theme)
}
export function readTheme(): Theme {
  return localStorage.getItem('linia.theme') === 'dark' ? 'dark' : 'light'
}
