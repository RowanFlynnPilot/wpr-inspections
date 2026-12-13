import { useState } from 'preact/hooks'
import { GUIDE, KITCHEN } from './copy.js'

const KEYS = ['priority', 'foundation', 'core']

/**
 * The county's three categories, shown on one drawn kitchen. Choosing a
 * category lights the parts of the kitchen it is about. The drawing is a
 * teaching picture: it never stands for a restaurant or a result.
 */
export default function Kitchen() {
  const [show, setShow] = useState('priority')
  const group = GUIDE[0]
  return (
    <div className="kitchen" data-show={show}>
      <h3>{group.heading}</h3>
      <div className="kitchen-body">
        <svg className="kitchen-art" viewBox="0 0 560 290" role="img" aria-label={KITCHEN.alt}
          fill="none" stroke-linecap="round" stroke-linejoin="round">
          {/* The room: always drawn, never lit. */}
          <g className="k-room">
            <path d="M20 20h520v230H20z" />
            <path d="M150 160h390v90H150z" />
            <path d="M286 160v90M392 160v90" />
          </g>

          {/* Core: the building and its upkeep. */}
          <g className="k" data-cat="core">
            <path className="k-fill" d="M20 250h520v24H20z" />
            <path d="M85 250v24M150 250v24M215 250v24M280 250v24M345 250v24M410 250v24M475 250v24" />
            <path d="M228 252l8 7-6 5 9 8" />
            <path className="k-fill" d="M150 118h390v42H150z" />
            <path d="M150 139h390M189 118v42M228 118v42M267 118v42M306 118v42M345 118v42M384 118v42M423 118v42M462 118v42M501 118v42" />
            <path d="M330 20v26" />
            <path className="k-fill" d="M308 62l10-16h24l10 16z" />
            <path d="M318 70l-5 9M330 72v10M342 70l5 9" />
          </g>

          {/* Priority: what directly keeps food safe. */}
          <g className="k" data-cat="priority">
            {/* Cooler */}
            <path className="k-fill" d="M40 62h90v188H40z" />
            <path d="M40 132h90M118 82v32M118 150v52" />
            <path d="M70 97v-18M61 83l18 10M79 83l-18 10" />
            {/* Range, with a pan on the heat */}
            <path className="k-fill" d="M166 172h104v66H166z" />
            <path d="M178 186h80M180 160h76" />
            <path className="k-fill" d="M190 146h56v10a6 6 0 0 1-6 6h-44a6 6 0 0 1-6-6z" />
            <path d="M246 150h30" />
            <path d="M204 138c-5-7 5-9 0-17M218 138c-5-7 5-9 0-17M232 138c-5-7 5-9 0-17" />
            {/* Water running at the hand sink */}
            <path className="k-fill" d="M412 160h92v18a10 10 0 0 1-10 10h-72a10 10 0 0 1-10-10z" />
            <path d="M446 160v-22a12 12 0 0 1 24 0v6" />
            <path d="M470 150v3M470 158v3M470 166v3" />
          </g>

          {/* Priority foundation: what makes the priority practices possible. */}
          <g className="k" data-cat="foundation">
            {/* Soap */}
            <path className="k-fill" d="M500 78h22v30a5 5 0 0 1-5 5h-12a5 5 0 0 1-5-5z" />
            <path d="M506 113v6M500 90h22" />
            {/* Paper towels */}
            <path className="k-fill" d="M408 74h44v26h-44z" />
            <path className="k-fill" d="M416 100h28v14l-7-4-7 4-7-4-7 4z" />
            {/* Probe thermometer on the counter */}
            <circle className="k-fill" cx="318" cy="150" r="9" />
            <path d="M318 150l4-5M327 150h46" />
            {/* Thermometer in the cooler */}
            <circle className="k-fill" cx="96" cy="100" r="8" />
            <path d="M96 100l3-5" />
          </g>
        </svg>

        <div className="kitchen-keys" role="group" aria-label={group.heading}>
          {group.items.map(([lead, text], n) => (
            <button type="button" key={lead} aria-pressed={show === KEYS[n]}
              onClick={() => setShow(KEYS[n])} onMouseEnter={() => setShow(KEYS[n])}>
              <span><strong>{lead}</strong> {text}</span>
              <span className="kitchen-lit">{KITCHEN.lit[KEYS[n]]}</span>
            </button>
          ))}
        </div>
      </div>
      <p className="muted">{KITCHEN.note}</p>
    </div>
  )
}
