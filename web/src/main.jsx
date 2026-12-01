import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
import Card from './Card.jsx'
import { getJson, usePostHeight } from './shared.js'
import './styles.css'

// `?card=<Facility ID>` renders one restaurant's status as a compact card
// for a story. Anything else is the full lookup.
const cardId = new URLSearchParams(window.location.search).get('card')

function CardPage() {
  usePostHeight()
  return <div className="page card-page"><Card id={cardId} getJson={getJson} /></div>
}

createRoot(document.getElementById('root')).render(
  <StrictMode>{cardId ? <CardPage /> : <App />}</StrictMode>,
)
