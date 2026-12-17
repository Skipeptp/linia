import { createRoot } from 'react-dom/client'
import App from './App'
import { applyTheme, readTheme } from './lib/theme'
import './styles/theme.css'
import './styles/global.css'
import './styles/components.css'

applyTheme(readTheme())
createRoot(document.getElementById('root')!).render(<App />)
