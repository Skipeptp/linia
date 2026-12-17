import { useState } from 'react'
import { applyTheme, readTheme } from '../lib/theme'

export function useTheme() {
  const [theme, setTheme] = useState(readTheme)
  function toggle() {
    const next = theme === 'dark' ? 'light' : 'dark'
    applyTheme(next)
    setTheme(next)
  }
  return { theme, toggle }
}
