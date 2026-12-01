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

  var frame = document.createElement('iframe')
  frame.src = card
    ? base + '?card=' + encodeURIComponent(card)
    : base + (record ? '#' + encodeURIComponent(record) : '')
  frame.title = card ? 'Restaurant inspection status' : 'Restaurant inspections lookup'
  frame.loading = 'lazy'
  frame.style.cssText = 'display:block;width:100%;border:0;min-height:' + (card ? '240px;max-width:640px' : '900px')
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
