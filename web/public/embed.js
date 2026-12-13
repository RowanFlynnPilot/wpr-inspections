/* Wausau Pilot & Review restaurant inspections: one-line embed.
 *
 *   <script src="https://<pages-host>/wpr-inspections/embed.js" async></script>
 *
 * Puts the lookup in an iframe where the script tag sits and keeps the
 * iframe as tall as its content. Optional: data-record="<Facility ID>" opens
 * one record.
 */
(function () {
  var script = document.currentScript
  if (!script) return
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

  var query = []
  if (card) query.push('card=' + encodeURIComponent(card))
  else if (unit) query.push('mode=search')
  else if (asked) query.push('q=' + encodeURIComponent(asked))
  if (theme === 'dark' || theme === 'auto' || theme === 'light') query.push('theme=' + theme)

  var frame = document.createElement('iframe')
  frame.src = base + (query.length ? '?' + query.join('&') : '')
    + (!card && !unit && record ? '#' + encodeURIComponent(record) : '')
  frame.title = card ? 'Restaurant inspection status'
    : unit ? 'Search restaurant inspections' : 'Restaurant inspections lookup'
  frame.loading = 'lazy'
  frame.style.cssText = 'display:block;width:100%;border:0;min-height:'
    + (card ? '240px;max-width:640px' : unit ? '170px;max-width:420px' : '900px')
  script.parentNode.insertBefore(frame, script.nextSibling)

  window.addEventListener('message', function (event) {
    if (event.source !== frame.contentWindow) return
    var data = event.data
    if (!data) return
    if (data.type === 'wpr-inspections:height' && data.height > 0) {
      frame.style.height = Math.ceil(data.height) + 'px'
      frame.style.minHeight = '0'
    }
    // The lookup swapped its list for a record (or back). If the reader had
    // scrolled down the list, bring the top of the lookup back into view.
    if (data.type === 'wpr-inspections:top' && frame.getBoundingClientRect().top < 0) {
      frame.scrollIntoView({ block: 'start' })
    }
  })
})()
