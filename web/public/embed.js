/* Wausau Pilot & Review restaurant inspections: one-line embed.
 *
 *   <script src="https://<pages-host>/wpr-inspections/embed.js" async></script>
 *
 * Puts the lookup in an iframe where the script tag sits and keeps the
 * iframe as tall as its content. Optional: data-record="<Facility ID>" opens
 * one record.
 *
 * A record has its own address on the page that holds the lookup:
 * <page>#record=<Facility ID>. Opening a record puts that in the address
 * bar, and arriving with it opens the record.
 *
 * data-offset="<pixels>": the height of a header that stays fixed to the top
 * of the page, so the lookup is not scrolled underneath it.
 */
(function () {
  var script = document.currentScript
  // A plugin that defers or delays scripts runs this with no currentScript.
  if (!script) {
    var tags = document.querySelectorAll('script[src*="wpr-inspections/embed.js"]')
    for (var n = 0; n < tags.length && !script; n++) if (!tags[n].wprInspectionsDone) script = tags[n]
  }
  if (!script) return
  script.wprInspectionsDone = true
  var base = script.src.replace(/embed\.js(\?.*)?$/, '')
  var record = script.getAttribute('data-record')
  // data-card="<Facility ID>": a compact status card for one restaurant,
  // for a story about it, instead of the whole lookup.
  var card = script.getAttribute('data-card')

  // data-mode="search": a small search box that opens the full lookup.
  var unit = script.getAttribute('data-mode') === 'search'
  // A search handed to the host page as ?wpr_q=... (the search box does this)
  // is passed on to the lookup.
  var asked = new URLSearchParams(window.location.search).get('wpr_q')

  // data-theme="dark" or "auto" (follow the reader's device). Leave it off on
  // a light page: the embed is light unless told otherwise.
  var theme = script.getAttribute('data-theme')

  // The full lookup (not a card or a search box) shares its records through
  // this page's own address.
  var full = !card && !unit
  function hostRecord() {
    var found = /^#record=(.+)$/.exec(window.location.hash)
    try { return found ? decodeURIComponent(found[1]) : '' } catch (e) { return '' }
  }
  if (full && hostRecord()) record = hostRecord()

  var query = []
  if (card) query.push('card=' + encodeURIComponent(card))
  else if (unit) query.push('mode=search')
  else if (asked) query.push('q=' + encodeURIComponent(asked))
  if (theme === 'dark' || theme === 'auto' || theme === 'light') query.push('theme=' + theme)
  if (full) {
    // Where the lookup lives, so "Copy link to this record" gives this page.
    var here = new URLSearchParams(window.location.search)
    here.delete('wpr_q')
    var rest = here.toString()
    query.push('page=' + encodeURIComponent(window.location.origin + window.location.pathname + (rest ? '?' + rest : '')))
  }

  var frame = document.createElement('iframe')
  frame.src = base + (query.length ? '?' + query.join('&') : '')
    + (!card && !unit && record ? '#' + encodeURIComponent(record) : '')
  frame.title = card ? 'Restaurant inspection status'
    : unit ? 'Search restaurant inspections' : 'Restaurant inspections lookup'
  frame.loading = 'lazy'
  frame.style.cssText = 'display:block;width:100%;border:0;min-height:'
    + (card ? '240px;max-width:640px' : unit ? '170px;max-width:420px' : '900px')
  var offset = parseInt(script.getAttribute('data-offset'), 10)
  if (offset > 0) frame.style.scrollMarginTop = offset + 'px'
  script.parentNode.insertBefore(frame, script.nextSibling)

  if (full) {
    // Back, forward or a hand-edited address: tell the lookup which record.
    window.addEventListener('hashchange', function () {
      if (window.location.hash && !/^#record=/.test(window.location.hash)) return
      frame.contentWindow.postMessage({ type: 'wpr-inspections:open', id: hostRecord() }, new URL(base).origin)
    })
  }

  window.addEventListener('message', function (event) {
    if (event.source !== frame.contentWindow) return
    var data = event.data
    if (!data) return
    if (data.type === 'wpr-inspections:height' && data.height > 0) {
      frame.style.height = Math.ceil(data.height) + 'px'
      frame.style.minHeight = '0'
    }
    // A record was opened or closed: keep this page's address in step, unless
    // the address points at some other part of the page.
    if (full && data.type === 'wpr-inspections:record' && typeof data.id === 'string') {
      var hash = window.location.hash
      var want = data.id ? '#record=' + encodeURIComponent(data.id) : ''
      if ((hash === '' || /^#record=/.test(hash)) && hash !== want) {
        window.history.replaceState(null, '', window.location.pathname + window.location.search + want)
      }
    }
    // The lookup swapped its list for a record (or back). If the reader had
    // scrolled down the list, bring the top of the lookup back into view.
    if (data.type === 'wpr-inspections:top' && frame.getBoundingClientRect().top < (offset > 0 ? offset : 0)) {
      frame.scrollIntoView({ block: 'start' })
    }
  })
})()
