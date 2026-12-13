import { render } from 'preact'
import App from './App.jsx'
import Card from './Card.jsx'
import Graphic from './Graphic.jsx'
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
//   ?graphic=social|chart a fixed-size picture for the monthly story (&month=YYYY-MM)
const graphic = ['social', 'chart'].includes(params.get('graphic')) ? params.get('graphic') : null

function Small({ children }) {
  usePostHeight()
  return <div className="page card-page">{children}</div>
}

function Root() {
  if (graphic) return <Graphic kind={graphic} month={params.get('month')} getJson={getJson} />
  if (cardId) return <Small><Card id={cardId} getJson={getJson} /></Small>
  if (searchUnit) return <Small><SearchUnit /></Small>
  return <App />
}

render(<Root />, document.getElementById('root'))
