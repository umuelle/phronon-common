/* The backoffice's pop-out menu (owner, 1 January 2027).
 *
 * Master: phronon_common/backoffice-menu.js, loaded in the head of every
 * backoffice base, so a menu kept open is open before the page is drawn.
 *
 * Resting the mouse on an entry for WAIT ms opens its subpages beside it; a
 * click goes to the entry's own page, as before. Arrow right opens by
 * keyboard, Escape closes. A touch screen has no resting mouse: a tap goes to
 * the page, whose tabs are the same subpages. "Account" opens on a click.
 * Also here: a table row's further actions behind a "⋯" button. */
(function () {
  'use strict';
  var WAIT = 300, LEAVE = 280, KEY = 'bo-menu-open';
  var root = document.documentElement;
  function kept() { try { return localStorage.getItem(KEY) === '1'; } catch (e) { return false; } }
  root.classList.toggle('bo-menu-open', kept());

  function menu(nav) {
    var open = null, timer = 0;
    function wide() { return root.classList.contains('bo-menu-open'); }
    function close(focus) {
      clearTimeout(timer);
      if (!open) return;
      var was = open; open = null;
      was.panel.classList.remove('is-open'); was.link.classList.remove('is-open');
      was.link.setAttribute('aria-expanded', 'false');
      if (focus) was.link.focus();
    }
    function show(entry) {
      clearTimeout(timer);
      if (open === entry || (wide() && !entry.account)) return;
      if (window.matchMedia('(max-width: 720px)').matches) return;
      close(false);
      open = entry;
      entry.panel.classList.add('is-open'); entry.link.classList.add('is-open');
      entry.link.setAttribute('aria-expanded', 'true');
      var at = entry.link.getBoundingClientRect(), high = entry.panel.offsetHeight;
      entry.panel.style.top = Math.max(12, Math.min(at.top, window.innerHeight - high - 12)) + 'px';
    }
    function wire(link, panel, account) {
      var entry = { link: link, panel: panel, account: account };
      link.setAttribute('aria-expanded', 'false');
      link.addEventListener('pointerenter', function (e) {
        if (e.pointerType !== 'mouse') return;
        clearTimeout(timer);
        timer = setTimeout(function () { show(entry); }, open ? 60 : WAIT);
      });
      function leave(e) {
        if (e.pointerType !== 'mouse') return;
        clearTimeout(timer);
        timer = setTimeout(function () { close(false); }, LEAVE);
      }
      link.addEventListener('pointerleave', leave);
      panel.addEventListener('pointerleave', leave);
      panel.addEventListener('pointerenter', function () { clearTimeout(timer); });
      link.addEventListener('keydown', function (e) {
        if (e.key !== 'ArrowRight') return;
        e.preventDefault(); show(entry);
        var first = open === entry && panel.querySelector('a, button');
        if (first) first.focus();
      });
      panel.addEventListener('keydown', function (e) {
        var all = Array.prototype.slice.call(panel.querySelectorAll('a, button')), i = all.indexOf(document.activeElement);
        if (e.key === 'ArrowDown' || e.key === 'ArrowUp') {
          e.preventDefault(); all[(i + (e.key === 'ArrowDown' ? 1 : all.length - 1)) % all.length].focus();
        } else if (e.key === 'ArrowLeft') { e.preventDefault(); close(true); }
      });
      if (account) link.addEventListener('click', function () { if (open === entry) close(false); else show(entry); });
    }
    Array.prototype.forEach.call(nav.querySelectorAll('.bo-nav__sub'), function (panel) {
      var link = panel.previousElementSibling;
      if (link && link.tagName === 'A') wire(link, panel, false);
    });
    function button(cls, icon, text) {
      var b = document.createElement('button');
      b.type = 'button'; b.className = cls; b.textContent = text; b.setAttribute('data-icon', icon);
      return b;
    }
    var user = nav.querySelector('.bo-nav__user');
    if (user && user.querySelector('a, button')) {
      var pin = button('bo-nav__pin', 'pin', ''), me = button('bo-nav__me', 'account', 'Account');
      var say = function () {
        pin.setAttribute('aria-pressed', wide() ? 'true' : 'false');
        pin.textContent = wide() ? 'Close the menu' : '';
        pin.setAttribute('aria-label', wide() ? 'Close the menu' : 'Keep the menu open');
        pin.title = wide() ? '' : 'Keep the menu open';
      };
      pin.addEventListener('click', function () {
        close(false); root.classList.toggle('bo-menu-open');
        try { localStorage.setItem(KEY, wide() ? '1' : '0'); } catch (e) { /* not remembered, still works */ }
        say();
      });
      say();
      nav.insertBefore(pin, user); nav.insertBefore(me, user);
      wire(me, user, true);
    }
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && open) close(true); });
    document.addEventListener('pointerdown', function (e) {
      if (open && !open.panel.contains(e.target) && !open.link.contains(e.target)) close(false);
    });
    nav.addEventListener('focusout', function (e) {
      if (open && e.relatedTarget && !open.panel.contains(e.relatedTarget) && e.relatedTarget !== open.link) close(false);
    });
  }

  /* A row keeps Manage in view; what else it offers stands behind "⋯". The
   * buttons are moved, never copied, so their forms, questions and listeners
   * stay theirs. */
  function rows() {
    var shown = null;
    function hide(focus) {
      if (!shown) return;
      shown.list.hidden = true; shown.button.setAttribute('aria-expanded', 'false');
      if (focus) shown.button.focus();
      shown = null;
    }
    Array.prototype.forEach.call(document.querySelectorAll('.bo-table td.col-actions'), function (cell) {
      var home = cell.querySelector('.row-actions') || cell;
      var more = Array.prototype.filter.call(home.children, function (el) {
        return !el.matches('.btn-primary, script, input') && (el.matches('.btn') || el.querySelector('.btn'));
      });
      if (more.length < 2 || !home.querySelector('.btn-primary')) return;
      var box = document.createElement('span'), b = document.createElement('button'), list = document.createElement('div');
      var name = cell.parentNode.querySelector('.col-name a');
      box.className = 'bo-more'; b.type = 'button'; b.className = 'bo-more__button'; b.textContent = '⋯';
      b.setAttribute('aria-expanded', 'false');
      b.setAttribute('aria-label', 'More actions' + (name ? ' for ' + name.textContent.trim().replace(/\s+/g, ' ') : ''));
      list.className = 'bo-more__menu'; list.hidden = true;
      more.forEach(function (el) { list.appendChild(el); });
      box.appendChild(b); box.appendChild(list); home.appendChild(box);
      /* A chosen action closes the menu first and leaves the focus on "⋯": a
       * dialog it opens gives the focus back to a button that is in view. */
      list.addEventListener('click', function (e) { if (e.target.closest('a, button')) hide(true); }, true);
      b.addEventListener('click', function () {
        var mine = shown && shown.list === list;
        hide(false);
        if (mine) return;
        list.hidden = false; b.setAttribute('aria-expanded', 'true'); shown = { list: list, button: b };
        var at = b.getBoundingClientRect(), under = at.bottom + 6;
        list.style.left = Math.max(8, at.right - list.offsetWidth) + 'px';
        list.style.top = (under + list.offsetHeight > window.innerHeight ? at.top - list.offsetHeight - 6 : under) + 'px';
      });
    });
    document.addEventListener('click', function (e) {
      if (shown && !shown.list.contains(e.target) && !shown.button.contains(e.target)) hide(false);
    });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape') hide(true); });
    window.addEventListener('scroll', function () { hide(false); }, true);
  }

  /* A session of today that is not closed stands above the list, with its code
   * large enough to read out. Built from its row, so it says what the row says;
   * today is the day on the educator's own computer. */
  function today() {
    if (!/\/dashboard\/?$/.test(location.pathname)) return;   // other pages list sessions for other ends
    var table = document.getElementById('sessions-table') || document.querySelector('.bo-table tr[data-date][data-code]');
    table = table && table.closest('table');
    if (!table || /[?&]archived=1/.test(location.search)) return;
    var d = new Date(), two = function (n) { return (n < 10 ? '0' : '') + n; };
    var day = d.getFullYear() + '-' + two(d.getMonth() + 1) + '-' + two(d.getDate());
    var row = Array.prototype.filter.call(table.querySelectorAll('tbody tr[data-date="' + day + '"]'), function (r) {
      var n = r.querySelector('.col-name');
      return n && !/\b(closed|completed?|finished)\b/i.test(r.textContent.replace(n.textContent, ''));
    })[0];
    var name = row && row.querySelector('.col-name a'), code = row && row.querySelector('a.code-chip');
    var manage = row && row.querySelector('.col-actions .btn-primary'), state = row && row.querySelector('td:not(.col-name) .state-badge');
    if (!name || !code || !manage) return;
    function el(tag, cls, text) { var e = document.createElement(tag); e.className = cls; if (text) e.textContent = text; return e; }
    var card = el('section', 'bo-today'), main = el('div', 'bo-today__main'), h = el('h2', 'bo-today__name'), link = el('a', '', name.textContent.trim());
    card.setAttribute('aria-label', "Today's session");
    link.href = name.href; h.appendChild(link);
    main.appendChild(el('p', 'bo-today__head', 'Today')); main.appendChild(h);
    if (state) { var line = el('div', 'bo-today__state'); line.appendChild(state.cloneNode(true)); main.appendChild(line); }
    var join = el('a', 'bo-today__code');
    join.href = code.href; join.target = '_blank'; join.rel = 'noopener';
    join.appendChild(el('b', '', code.textContent.trim())); join.appendChild(el('span', '', 'Join sheet'));
    var go = el('a', 'btn btn-primary', 'Manage'); go.href = manage.href;
    card.appendChild(main); card.appendChild(join); card.appendChild(go);
    var above = document.querySelector('.table-controls'), at = above && above.parentNode.contains(table) ? above : table.closest('.bo-table-wrap') || table;
    at.parentNode.insertBefore(card, at);
  }

  function start() {
    Array.prototype.forEach.call(document.querySelectorAll('.bo-nav--rail'), menu);
    if (document.querySelector('.bo-nav--rail')) { today(); rows(); }
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
}());
