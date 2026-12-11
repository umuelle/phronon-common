'use strict';
/* The educator's frame in the preview of the screens (owner, 11 December 2026;
 * TO DO FL-167): the frame marked data-fit-frame in each tool's gallery. CSP:
 * script-src 'self'. flow-preview.js grows the participant's frame to its page;
 * this grows the educator's frame the same way, so neither has a scrollbar of
 * its own.
 */
(function () {
  var frame = document.querySelector('[data-fit-frame]');
  if (!frame) return;
  function fit() {
    try {
      var doc = frame.contentDocument;
      if (!doc || !doc.body) return;
      frame.style.height = '200px';           // collapse first, or the frame can only grow
      var h = Math.max(doc.body.scrollHeight, doc.documentElement.scrollHeight);
      frame.style.height = (h > 200 ? h + 24 : 900) + 'px';
    } catch (err) {
      frame.style.height = '900px';
    }
  }
  frame.addEventListener('load', function () { fit(); window.setTimeout(fit, 400); window.setTimeout(fit, 1500); });
  window.addEventListener('resize', fit);
  // the participant's width buttons change the room the educator's frame has
  Array.prototype.forEach.call(document.querySelectorAll('[data-preview-width]'), function (b) {
    b.addEventListener('click', function () { window.setTimeout(fit, 50); });
  });
}());
