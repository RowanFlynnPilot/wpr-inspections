import { useEffect } from 'preact/hooks'

const DATA = `${import.meta.env.BASE_URL}data/`

export async function getJson(path) {
  // index.html starts the lookup's two files early; use each of those once.
  const early = window.__wprEarly && window.__wprEarly[path]
  if (early) delete window.__wprEarly[path]
  const response = await (early || fetch(DATA + path))
  if (!response.ok) throw new Error(`${path}: HTTP ${response.status}`)
  return response.json()
}

/** Tell a parent page how tall the embed is, so its iframe can fit. */
export function usePostHeight() {
  useEffect(() => {
    if (window.parent === window) return undefined
    const post = () => window.parent.postMessage(
      // body, not documentElement: the root never reports less than the iframe's
      // own height, so the frame could grow but never shrink.
      { type: 'wpr-inspections:height', height: Math.ceil(document.body.getBoundingClientRect().height) }, '*')
    const observer = new ResizeObserver(post)
    observer.observe(document.body)
    post()
    return () => observer.disconnect()
  }, [])
}

/**
 * The address of the page this lookup is embedded in, as embed.js passed it
 * (`?page=`). '' when the lookup stands alone or the value is not a web address.
 */
export function hostPage() {
  if (window.parent === window) return ''
  try {
    const url = new URL(new URLSearchParams(window.location.search).get('page') || '')
    return /^https?:$/.test(url.protocol) ? url.origin + url.pathname + url.search : ''
  } catch {
    return ''
  }
}

/**
 * A link that opens one record. On a page that embeds the lookup a record is
 * `<page>#record=<id>`; on the lookup's own address it is `#<id>`.
 */
export function recordLink(id, page = hostPage()) {
  return page
    ? `${page}#record=${encodeURIComponent(id)}`
    : `${window.location.origin}${window.location.pathname}#${encodeURIComponent(id)}`
}
