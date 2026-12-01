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

  var frame = document.createElement('iframe')
  frame.src = base + (record ? '#' + encodeURIComponent(record) : '')
  frame.title = 'Restaurant inspections lookup'
  frame.loading = 'lazy'
  frame.style.cssText = 'display:block;width:100%;border:0;min-height:900px'
  script.parentNode.insertBefore(frame, script.nextSibling)

  window.addEventListener('message', function (event) {
    if (event.source !== frame.contentWindow) return
    var data = event.data
    if (data && data.type === 'wpr-inspections:height' && data.height > 0) {
      frame.style.height = Math.ceil(data.height) + 'px'
      frame.style.minHeight = '0'
    }
  })
})()
