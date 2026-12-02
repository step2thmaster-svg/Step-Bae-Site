import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import './index.css'
import WatchPage from './WatchPage.jsx'

createRoot(document.getElementById('root')).render(
  <StrictMode>
    <WatchPage />
  </StrictMode>,
)
