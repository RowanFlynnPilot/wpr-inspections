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
