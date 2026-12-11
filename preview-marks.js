'use strict';
/* Preview the screens: on the educator's frame, mark what the step before
 * changed (owner, 11 December 2026; TO DO FL-167). The page carries
 * <script type="application/json" id="preview-marks">, a list of CSS
 * selectors of the page's own elements that the tool's domain_preview names
 * for the step; the first match of each gets the class .preview-changed
 * (backoffice-core.css: a table row is filled yellow, anything else outlined).
 * A selector the browser refuses is skipped, so one typo cannot cost the
 * other marks. CSP: script-src 'self'.
 */
(function () {
  var data = document.getElementById('preview-marks');
  if (!data) return;
  var selectors;
  try {
    selectors = JSON.parse(data.textContent);
  } catch (err) {
    return;
  }
  if (!Array.isArray(selectors)) return;
  selectors.forEach(function (selector) {
    var el = null;
    try {
      el = document.querySelector(selector);
    } catch (err) {
      return;
    }
    if (el) el.classList.add('preview-changed');
  });
}());
