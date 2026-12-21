/* The join/share card as a picture: download it as a JPG, or copy it.
 *
 * Master copy — phronon_common/share-card-download.js. Do not edit a tool's copy;
 * edit this and run server-ops/sync_shared_assets.py --write.
 *
 * Usage in a template (needs html2canvas loaded first):
 *
 *   <button type="button" class="share-btn btn btn-secondary btn-sm"
 *           data-share-download>Download JPG</button>
 *   <script src="/static/vendor/html2canvas-1.4.1.min.js" defer></script>
 *   <script src="/static/js/share-card-download.js" defer></script>
 *
 * The script puts a "Copy image" button after the download button, wherever the
 * browser can put a picture on the clipboard; a tool's template adds nothing.
 * The clipboard takes a PNG (no browser accepts a JPEG there). A page in another
 * language gives its words on the download button: data-copy-image-label,
 * data-copied-label, data-copy-failed-label.
 *
 * It also counts the session code's characters for share-card.css, which sizes
 * the code so that it stays on one line.
 *
 * The file is named after the join code, so an educator who downloads several
 * cards gets ABC123.jpg / XYZ789.jpg rather than three copies of "card.jpg".
 * Resolution order: data-share-code on the button, then .share-class-code text,
 * then "join-card".
 *
 * The script wires itself up on DOMContentLoaded rather than going through each
 * tool's click dispatcher — the tools do not share one, and an inline handler
 * would break the CSP (script-src 'self' + nonce, no unsafe-inline).
 *
 * Why the SVG pre-pass: most tools render the QR code as inline <svg>, and the
 * rest use <img src="….svg">. html2canvas rasterises neither reliably — the QR
 * comes out blank, which is the one part of the card that has to survive. So
 * every SVG is rendered to a PNG first, swapped in for the capture, and put back
 * afterwards. JPEG has no alpha either, hence the explicit white background.
 */
(function () {
  'use strict';

  var SCALE = 2;           // 2× for a crisp image in Word / e-mail
  var JPEG_QUALITY = 0.95;

  function codeFor(button, card) {
    var explicit = button.getAttribute('data-share-code');
    if (explicit && explicit.trim()) return explicit.trim();
    var el = card.querySelector('.share-class-code');
    var text = el ? el.textContent : '';
    return (text && text.trim()) ? text.trim() : 'join-card';
  }

  /* Safe on every OS: letters, digits, dash, underscore; collapse the rest. */
  function toFilename(code) {
    var cleaned = code.replace(/\s+/g, '').replace(/[^A-Za-z0-9_-]/g, '-');
    cleaned = cleaned.replace(/-{2,}/g, '-').replace(/^-|-$/g, '');
    return (cleaned || 'join-card') + '.jpg';
  }

  /* Rasterise one <svg> element to a PNG data URI at its on-screen size. */
  function svgToPng(svg) {
    return new Promise(function (resolve, reject) {
      var rect = svg.getBoundingClientRect();
      var w = Math.max(1, Math.round(rect.width || svg.clientWidth || 200));
      var h = Math.max(1, Math.round(rect.height || svg.clientHeight || 200));

      var clone = svg.cloneNode(true);
      clone.setAttribute('width', w);
      clone.setAttribute('height', h);
      if (!clone.getAttribute('xmlns')) {
        clone.setAttribute('xmlns', 'http://www.w3.org/2000/svg');
      }

      var xml = new XMLSerializer().serializeToString(clone);
      var img = new Image();
      img.onload = function () {
        var canvas = document.createElement('canvas');
        canvas.width = w * SCALE;
        canvas.height = h * SCALE;
        var ctx = canvas.getContext('2d');
        ctx.fillStyle = '#ffffff';
        ctx.fillRect(0, 0, canvas.width, canvas.height);
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height);
        resolve({ dataUrl: canvas.toDataURL('image/png'), width: w, height: h });
      };
      img.onerror = function () { reject(new Error('SVG rasterisation failed')); };
      img.src = 'data:image/svg+xml;charset=utf-8,' + encodeURIComponent(xml);
    });
  }

  /* Swap every SVG in the card for an equivalent PNG <img>.
   * Returns a function that puts the originals back. */
  function replaceSvgs(card) {
    var undo = [];

    var inline = Array.prototype.slice.call(card.querySelectorAll('svg'));
    var imgs = Array.prototype.slice.call(card.querySelectorAll('img'))
      .filter(function (img) { return /\.svg(\?|#|$)/i.test(img.getAttribute('src') || ''); });

    var work = inline.map(function (svg) {
      return svgToPng(svg).then(function (png) {
        var img = new Image();
        img.src = png.dataUrl;
        img.width = png.width;
        img.height = png.height;
        var parent = svg.parentNode;
        parent.replaceChild(img, svg);
        undo.push(function () { parent.replaceChild(svg, img); });
      });
    }).concat(imgs.map(function (img) {
      /* Same-origin SVG file: fetch it, inline it, rasterise it. */
      return fetch(img.src)
        .then(function (r) { return r.text(); })
        .then(function (text) {
          var holder = document.createElement('div');
          holder.innerHTML = text;
          var svg = holder.querySelector('svg');
          if (!svg) return;
          var rect = img.getBoundingClientRect();
          svg.setAttribute('width', Math.max(1, Math.round(rect.width || 200)));
          svg.setAttribute('height', Math.max(1, Math.round(rect.height || 200)));
          holder.style.cssText = 'position:absolute;left:-99999px;top:0';
          document.body.appendChild(holder);
          return svgToPng(svg).then(function (png) {
            document.body.removeChild(holder);
            var original = img.getAttribute('src');
            img.setAttribute('src', png.dataUrl);
            undo.push(function () { img.setAttribute('src', original); });
          });
        })
        .catch(function () { /* leave the <img> as-is; html2canvas may still cope */ });
    }));

    return Promise.all(work).then(function () {
      return function restore() {
        undo.forEach(function (fn) {
          try { fn(); } catch (e) { /* card is being torn down anyway */ }
        });
      };
    });
  }

  function download(blob, filename) {
    var url = URL.createObjectURL(blob);
    var a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(function () { URL.revokeObjectURL(url); }, 1000);
  }

  /* The card as a canvas, without its on-screen controls. The page is put back
   * as it was, also when the picture fails. .print-hide already marks the
   * controls for the print stylesheet. */
  function picture(card) {
    if (typeof window.html2canvas !== 'function') {
      return Promise.reject(new Error('html2canvas did not load.'));
    }
    var hidden = Array.prototype.slice.call(card.querySelectorAll('.print-hide'));
    var before = hidden.map(function (el) { return el.style.visibility; });
    hidden.forEach(function (el) { el.style.visibility = 'hidden'; });

    var restoreSvgs = function () {};
    function putBack() {
      restoreSvgs();
      hidden.forEach(function (el, n) { el.style.visibility = before[n]; });
    }

    return replaceSvgs(card)
      .then(function (restore) {
        restoreSvgs = restore;
        return window.html2canvas(card, {
          backgroundColor: '#ffffff',   // JPEG has no transparency
          scale: SCALE,
          useCORS: true,
          logging: false
        });
      })
      .then(function (canvas) { putBack(); return canvas; },
            function (err) { putBack(); throw err; });
  }

  function toBlob(canvas, type, quality) {
    return new Promise(function (resolve, reject) {
      canvas.toBlob(function (blob) {
        if (blob) resolve(blob);
        else reject(new Error('canvas.toBlob returned nothing'));
      }, type, quality);
    });
  }

  /* One picture at a time: a second capture would photograph the first one's
   * half-swapped page. */
  function setBusy(card, busy) {
    var buttons = card.querySelectorAll('[data-share-download], [data-share-copy]');
    Array.prototype.forEach.call(buttons, function (b) { b.disabled = busy; });
  }

  function downloadCard(button) {
    var card = document.querySelector('.share-card');
    if (!card) return;
    var label = button.textContent;
    setBusy(card, true);
    button.textContent = 'Preparing…';
    picture(card)
      .then(function (canvas) { return toBlob(canvas, 'image/jpeg', JPEG_QUALITY); })
      .then(function (blob) { download(blob, toFilename(codeFor(button, card))); })
      .catch(function (err) {
        window.alert('Sorry — the image could not be generated. ' + (err && err.message ? err.message : ''));
      })
      .then(function () {
        setBusy(card, false);
        button.textContent = label;
      });
  }

  function canCopyPictures() {
    return !!(window.ClipboardItem && navigator.clipboard && navigator.clipboard.write);
  }

  function copyCard(button, words) {
    var card = document.querySelector('.share-card');
    if (!card) return;
    setBusy(card, true);
    /* write() is called inside the click with the PROMISE of a picture: Safari
     * refuses a write that starts after the picture is ready, because by then
     * the click is over. */
    var png = picture(card).then(function (canvas) { return toBlob(canvas, 'image/png'); });
    var written;
    try {
      written = navigator.clipboard.write([new window.ClipboardItem({ 'image/png': png })]);
    } catch (e) {
      written = Promise.reject(e);
    }
    /* Both are awaited: the page is back in order before the button is. */
    Promise.all([written, png]).then(function () {
      button.style.minWidth = button.offsetWidth + 'px';   // the row does not jump
      button.textContent = words.copied;
      setTimeout(function () {
        button.textContent = words.copy;
        button.style.minWidth = '';
      }, 2000);
    }, function () {
      return png.catch(function () {}).then(function () { window.alert(words.failed); });
    }).then(function () { setBusy(card, false); });
  }

  function addCopyButton(downloadButton) {
    if (!canCopyPictures()) return;
    var words = {
      copy: downloadButton.getAttribute('data-copy-image-label') || 'Copy image',
      copied: downloadButton.getAttribute('data-copied-label') || 'Copied!',
      failed: downloadButton.getAttribute('data-copy-failed-label') ||
        'The image could not be copied. Please download it instead.'
    };
    var button = document.createElement('button');
    button.type = 'button';
    button.className = downloadButton.className;
    button.setAttribute('data-share-copy', '');
    button.setAttribute('aria-live', 'polite');
    button.textContent = words.copy;
    button.addEventListener('click', function () { copyCard(button, words); });
    downloadButton.insertAdjacentElement('afterend', button);
  }

  /* share-card.css divides the box by this number (6 where it is not set). */
  function countCode(el) {
    var n = el.textContent.trim().length;
    if (n) el.style.setProperty('--share-code-chars', String(n));
  }

  function wire() {
    Array.prototype.forEach.call(document.querySelectorAll('.share-class-code'), countCode);
    var buttons = document.querySelectorAll('[data-share-download]');
    Array.prototype.forEach.call(buttons, function (button) {
      button.addEventListener('click', function () { downloadCard(button); });
      addCopyButton(button);
    });
  }

  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', wire);
  } else {
    wire();
  }
})();
