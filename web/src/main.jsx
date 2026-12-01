import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import App from './App.jsx'
import Card from './Card.jsx'
import SearchUnit from './SearchUnit.jsx'
import { getJson, usePostHeight } from './shared.js'
import './styles.css'

// The same build serves three things, chosen by the address:
//   ?card=<Facility ID>   one restaurant's status as a compact card, for a story
//   ?mode=search          a small search box that opens the full lookup
//   anything else         the full lookup (?q=<words> starts it with a search)
const params = new URLSearchParams(window.location.search)
const cardId = params.get('card')
const searchUnit = params.get('mode') === 'search'

function Small({ children }) {
  usePostHeight()
  return <div className="page card-page">{children}</div>
}

function Root() {
  if (cardId) return <Small><Card id={cardId} getJson={getJson} /></Small>
  if (searchUnit) return <Small><SearchUnit /></Small>
  return <App />
}

createRoot(document.getElementById('root')).render(<StrictMode><Root /></StrictMode>)
