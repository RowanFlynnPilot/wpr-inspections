import badgeUrl from './assets/wpr-typewriter-badge.png'
import { LOOKUP_PAGE_URL } from './config.js'
import { SEARCH_UNIT } from './copy.js'

/**
 * A small search box for a sidebar or the foot of a story: `?mode=search`.
 * It holds no data. Submitting opens the full lookup with the search filled in.
 *
 * On the standalone lookup the search travels as `?q=`. On a WordPress page
 * that hosts the lookup through embed.js it travels as `?wpr_q=`, which
 * embed.js passes into the iframe.
 */
export default function SearchUnit() {
  const action = LOOKUP_PAGE_URL || `${window.location.origin}${window.location.pathname}`
  return (
    <form className="unit" action={action} method="get" target="_top" role="search">
      <div className="card-flag">
        <img src={badgeUrl} alt="" width="32" height="32" />
        <span>Wausau Pilot &amp; Review</span>
      </div>
      <label htmlFor="unit-q">{SEARCH_UNIT.label}</label>
      <div className="unit-row">
        <input id="unit-q" name={LOOKUP_PAGE_URL ? 'wpr_q' : 'q'} type="search" required
          placeholder="Restaurant name" autocomplete="off" spellcheck={false} />
        <button type="submit">Look up</button>
      </div>
      <p className="muted">{SEARCH_UNIT.note}</p>
    </form>
  )
}
