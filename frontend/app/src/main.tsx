import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './styles/tokens.css'
import './styles/samba.css'
import './styles/assistant.css'
import './styles/prototype.css'
import { PrototypeApp } from './prototype/PrototypeApp'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <PrototypeApp />
  </StrictMode>,
)
