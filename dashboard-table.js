/**
 * dashboard-table.js — search + sort + optional pagination for backoffice tables.
 *
 * MASTER COPY: phronon_common/dashboard-table.js. Do not edit a tool's copy —
 * `server-ops/sync_shared_assets.py` overwrites it and reports the drift.
 *
 * Consolidated 26 August 2026 (FL-030). Eight tools carried eight versions of
 * this file: five were 94–99.5% identical to Layoff's, Whiteout's was the same
 * logic reformatted, and Moral Mirror's was the same API written more tersely.
 * What actually differed between them was the block of `initSortableTable(...)`
 * calls at the FOOT of the file — which table, which searchable columns —
 * which is configuration, not code. That block now lives in each tool's own
 * `static/js/dashboard-table-local.js`, loaded after this file, exactly as
 * `actions-local.js` sits behind the shared `actions.js` (FL-017).
 *
 * This engine is therefore byte-identical everywhere, and every tool gets the
 * pagination support all eight copies already had and only some used.
 *
 * Hooks into:
 *   <input id="{prefix}-search">       — text filter
 *   <table id="{prefix}-table">        — sortable table
 *   <tr data-name=… data-code=…>       — row metadata for filter + sort
 *   <th class="sortable-col" data-sort="text|date|number" data-sort-key="…">
 *   <p id="{prefix}-empty-msg">        — shown when no rows match
 *
 * Optional (pass as 4th argument object):
 *   pageSizeId   — id of a <select> controlling rows per page
 *   paginationId — id of a container for Prev/Next buttons + info line
 *   countId      — id of an element to fill with "14 sessions"
 *   countNoun    — the singular noun for that count (default "row")
 *   filters      — [{selectId, key}, …]: each <select> narrows the table to
 *                  rows whose data-{key} equals its value. An empty value
 *                  means "no filter".
 *
 * THE DEFAULT FOR A NEW PROJECT (owner, 3 December 2026: "whenever we do any
 * project that uses phronon commons, this should be the default for all
 * tables"): `initAllTables()`, at the foot of this file. A tool whose
 * dashboard-table-local.js is the one line `initAllTables();` gives EVERY
 * table.bo-table of its back office search, sorting, filters and rows per
 * page, with no markup written by hand:
 *
 *   <table class="bo-table" id="…-table">       search, sorting, rows per page
 *   <table class="bo-table" data-table="sort">  sorting only (a few fixed rows)
 *   <table class="bo-table" data-table="plain"> left alone
 *   <th data-filter>                            a filter for this column
 *   <th data-sort="number|date|text">           how the column sorts (found
 *                                               from its cells when not given)
 *   <td data-sort-value="2026-12-03">           what the cell sorts by
 *
 * It builds the controls and the rows' data and then calls initSortableTable,
 * so there is one engine. A table that already has its search field written
 * in the template is left to the tool's own initSortableTable call. First
 * used by The Ultimate Case Guide, where it was written.
 *
 * A table marked `data-table-auto` asks for this by itself, whatever the tool
 * does: the shared Users page (account_templates/users.html) is such a table,
 * which is how it has its controls in every tool. This file wires those
 * tables when the page has loaded; a table is never wired twice.
 */
'use strict';

function initSortableTable(tableId, searchId, searchKeys, options) {
  const table = document.getElementById(tableId);
  if (!table) return;
  // A table that initAllTables wired (below) is wired once: a tool's older
  // call for the same table, such as one for the shared Users page from the
  // time each tool had its own, finds it done and leaves it.
  if (table.dataset.tableWired && !(options && options.fromAll)) return;

  const tbody       = table.querySelector('tbody');
  const searchInput = document.getElementById(searchId);
  const emptyMsg    = document.getElementById(tableId.replace('-table', '-empty-msg'));

  const pageSizeSelect = options && options.pageSizeId
    ? document.getElementById(options.pageSizeId) : null;
  const paginationEl = options && options.paginationId
    ? document.getElementById(options.paginationId) : null;
  // Optional running count ("14 sessions"), for pages that showed one before
  // they were moved onto this engine. countNoun is singular; an "s" is added
  // for every other number, which is all the fleet's nouns need.
  const countEl = options && options.countId
    ? document.getElementById(options.countId) : null;
  const countNoun = (options && options.countNoun) || 'row';
  // Dropdown filters, added 26 August 2026 with the tenth copy of this engine
  // (FL-030). Inequality's sessions table narrows by status, mode and
  // is-test, which is why it had kept a private re-implementation: search
  // alone could not express it.
  const filters = ((options && options.filters) || [])
    .map(f => ({ el: document.getElementById(f.selectId), key: f.key, list: !!f.list }))
    .filter(f => f.el);

  function listOf(text) { return text.split(',').map(v => v.trim()).filter(v => v !== ''); }

  let pageSize = pageSizeSelect ? (parseInt(pageSizeSelect.value) || 0) : 0;
  let page = 1;
  let visibleRows = [];

  // --- Render (filter + paginate) ----------------------------------------
  function render() {
    const term    = searchInput ? searchInput.value.trim().toLowerCase() : '';
    const allRows = Array.from(tbody.querySelectorAll('tr'));
    visibleRows   = allRows.filter(row => {
      // STRICT string compare against '', not a truthiness test: a filter
      // whose values are "0" and "1" — "is this a test class?" — would treat
      // "0" as "no filter selected" and silently show everything.
      for (const f of filters) {
        if (f.el.value === '') continue;
        // A cell that holds a list (a post's keywords): any one of them.
        if (f.list ? listOf(String(row.dataset[f.key] || '')).indexOf(f.el.value) === -1
                   : String(row.dataset[f.key]) !== f.el.value) {
          return false;
        }
      }
      if (!term) return true;
      const haystack = (searchKeys || []).map(k => row.dataset[k] || '').join(' ').toLowerCase();
      return haystack.includes(term);
    });

    allRows.forEach(r => { r.style.display = 'none'; });
    const start = pageSize > 0 ? (page - 1) * pageSize : 0;
    const end   = pageSize > 0 ? start + pageSize : visibleRows.length;
    visibleRows.slice(start, end).forEach(r => { r.style.display = ''; });

    if (emptyMsg) emptyMsg.hidden = visibleRows.length > 0;
    if (countEl) {
      countEl.textContent = visibleRows.length + ' ' + countNoun
        + (visibleRows.length === 1 ? '' : 's');
    }
    if (paginationEl) renderPagination();
  }

  function renderPagination() {
    const total = visibleRows.length;
    if (!paginationEl) return;
    if (pageSize === 0 || total === 0) { paginationEl.innerHTML = ''; return; }
    const totalPages = Math.ceil(total / pageSize);
    const from = Math.min((page - 1) * pageSize + 1, total);
    const to   = Math.min(page * pageSize, total);
    paginationEl.innerHTML =
      '<span class="pagination-info">Showing ' + from + '–' + to + ' of ' + total + '</span>' +
      '<button class="btn btn-sm btn-secondary" data-go="' + (page - 1) + '"' + (page <= 1 ? ' disabled' : '') + '>← Prev</button>' +
      '<button class="btn btn-sm btn-secondary" data-go="' + (page + 1) + '"' + (page >= totalPages ? ' disabled' : '') + '>Next →</button>';
    paginationEl.querySelectorAll('[data-go]').forEach(btn => {
      btn.addEventListener('click', () => { page = +btn.dataset.go; render(); });
    });
  }

  if (searchInput) {
    searchInput.addEventListener('input', () => { page = 1; render(); });
  }
  filters.forEach(f => {
    f.el.addEventListener('change', () => { page = 1; render(); });
  });
  if (pageSizeSelect) {
    pageSizeSelect.addEventListener('change', () => {
      pageSize = parseInt(pageSizeSelect.value) || 0;
      page = 1;
      render();
    });
  }

  // --- Sort ---------------------------------------------------------------
  let currentSort = null;
  let currentDir  = 'asc';

  const sortableHeaders = table.querySelectorAll('th.sortable-col');
  sortableHeaders.forEach(th => {
    th.classList.add('sortable');
    th.tabIndex = 0;
    th.setAttribute('role', 'button');
    th.setAttribute('aria-sort', 'none');
    th.addEventListener('click', () => sortBy(th));
    th.addEventListener('keydown', e => {
      if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); sortBy(th); }
    });
  });

  function compareText(a, b) {
    return a.localeCompare(b, undefined, { numeric: true, sensitivity: 'base' });
  }
  function compareDate(a, b) {
    if (!a && !b) return 0; if (!a) return 1; if (!b) return -1;
    return a.localeCompare(b);
  }
  function compareNumber(a, b) {
    return (parseFloat(a) || 0) - (parseFloat(b) || 0);
  }

  function sortBy(th) {
    const key  = th.dataset.sortKey;
    const type = th.dataset.sort || 'text';
    if (currentSort === key) {
      currentDir = currentDir === 'asc' ? 'desc' : 'asc';
    } else {
      currentSort = key;
      currentDir  = 'asc';
    }
    sortableHeaders.forEach(h => {
      h.classList.remove('is-sorted-asc', 'is-sorted-desc');
      h.setAttribute('aria-sort', 'none');
    });
    th.classList.add(currentDir === 'asc' ? 'is-sorted-asc' : 'is-sorted-desc');
    th.setAttribute('aria-sort', currentDir === 'asc' ? 'ascending' : 'descending');

    const cmpFn = type === 'date' ? compareDate
                : type === 'number' ? compareNumber : compareText;
    Array.from(tbody.querySelectorAll('tr'))
      .sort((rowA, rowB) => {
        const a = (rowA.dataset[key] || '').toLowerCase();
        const b = (rowB.dataset[key] || '').toLowerCase();
        return currentDir === 'asc' ? cmpFn(a, b) : -cmpFn(a, b);
      })
      .forEach(row => tbody.appendChild(row));
    page = 1;
    render();
  }

  render();
}

// --- Every table of a back office, by default -------------------------------
function initAllTables(foreignTables, selector) {
  // Tables the tool does not draw itself: what the attributes would say, by
  // the table's id and its headers' words. The shared Users page is known.
  var FOREIGN = Object.assign({ 'users-table': { filters: ['Role', 'Status'] } }, foreignTables || {});
  var PAGE_SIZES = [10, 25, 50, 100, 0];
  var DEFAULT_PAGE_SIZE = 25;
  var made = 0;

  function el(tag, attrs, text) {
    var node = document.createElement(tag);
    Object.keys(attrs || {}).forEach(function (k) { node.setAttribute(k, attrs[k]); });
    if (text != null) node.textContent = text;
    return node;
  }

  // "Role" -> "roles", "Status" -> "statuses", "Category" -> "categories", "Keywords" -> "keywords".
  function plural(label) {
    var w = label.toLowerCase();
    if (/(ss|us|x|ch|sh)$/.test(w)) return w + 'es';
    if (/s$/.test(w)) return w;                       // "Keywords" already is
    if (/[^aeiou]y$/.test(w)) return w.slice(0, -1) + 'ies';
    return w + 's';
  }

  function words(node) { return (node.textContent || '').replace(/\s+/g, ' ').trim(); }

  function cellValue(td, isFilter) {
    if (td.dataset.sortValue != null) return td.dataset.sortValue;
    if (isFilter) {
      var badge = td.querySelector('.state-badge, .role-badge');
      if (badge) return words(badge);
    }
    return words(td);
  }

  function wire(table) {
    var mode = table.dataset.table || 'full';
    var tbody = table.tBodies[0];
    var head = table.tHead && table.tHead.rows[0];
    if (mode === 'plain' || !tbody || !head || table.dataset.tableWired) return;
    // A table whose controls stand in the template is the tool's own to wire.
    if (table.id && document.getElementById(table.id.replace(/-table$/, '-search'))) return;
    table.dataset.tableWired = '1';
    if (!table.id || !/-table$/.test(table.id)) table.id = (table.id || 'bo' + (++made)) + '-table';
    var prefix = table.id.replace(/-table$/, '');
    var foreign = FOREIGN[table.id] || {};
    var rows = Array.prototype.slice.call(tbody.rows);
    var keys = [];
    var filters = [];

    Array.prototype.forEach.call(head.cells, function (th, i) {
      var label = words(th);
      if (!label || th.classList.contains('col-check') || th.classList.contains('col-actions')) return;
      var key = 'c' + i;
      var isFilter = th.hasAttribute('data-filter') || (foreign.filters || []).indexOf(label) !== -1;
      var values = rows.map(function (row) {
        var td = row.cells[i];
        var value = td ? cellValue(td, isFilter) : '';
        row.dataset[key] = value;
        return value;
      });
      if (!th.dataset.sort) {
        var filled = values.filter(function (v) { return v !== '' && v !== '—' && v !== 'never'; });
        th.dataset.sort = filled.length && filled.every(function (v) { return /^-?[\d.,]+$/.test(v); }) ? 'number'
          : filled.length && filled.every(function (v) { return /^\d{4}-\d{2}(-\d{2})?/.test(v); }) ? 'date' : 'text';
      }
      th.dataset.sortKey = key;
      th.classList.add('sortable-col');
      keys.push(key);
      if (isFilter && mode === 'full') {
        var isList = th.getAttribute('data-filter') === 'list';
        if (isList) {
          values = values.join(',').split(',').map(function (v) { return v.trim(); });
        }
        filters.push({ key: key, label: label, values: values, list: isList,
                       all: th.getAttribute('data-filter-all') || 'All ' + plural(label) });
      }
    });

    if (mode !== 'full') { initSortableTable(table.id, null, null, { fromAll: true }); return; }

    // The controls, in two rows above the table (owner, 3 December 2026, from
    // the Items page of Controversy Generator): rows per page with the pager,
    // then the search field with the filters beside it, all of one height.
    // Their look is backoffice-core.css (.table-tools); it does not lean on a
    // tool's own rules for form fields.
    var wrap = table.closest('.bo-table-wrap') || table;
    var options = { pageSizeId: prefix + '-page-size', paginationId: prefix + '-pagination', filters: [], fromAll: true };
    var tools = el('div', { 'class': 'table-tools' });
    var top = el('div', { 'class': 'table-tools__row table-tools__row--top' });
    var sizeLabel = el('label', { 'class': 'table-tools__size' }, 'Show: ');
    var size = el('select', { id: options.pageSizeId, 'class': 'table-tools__select table-tools__select--size' });
    PAGE_SIZES.forEach(function (n) {
      var option = el('option', { value: String(n) }, n ? String(n) : 'All');
      if (n === DEFAULT_PAGE_SIZE) option.selected = true;
      size.appendChild(option);
    });
    sizeLabel.appendChild(size);
    sizeLabel.appendChild(document.createTextNode(' per page'));
    top.appendChild(sizeLabel);
    top.appendChild(el('div', { 'class': 'table-pagination table-tools__pager', id: options.paginationId }));
    tools.appendChild(top);
    var find = el('div', { 'class': 'table-tools__row' });
    find.appendChild(el('input', { type: 'search', id: prefix + '-search', 'class': 'table-tools__search',
      placeholder: 'Search this table…', 'aria-label': 'Search this table', autocomplete: 'off' }));
    filters.forEach(function (f, n) {
      var select = el('select', { id: prefix + '-filter-' + n, 'class': 'table-tools__select', 'aria-label': 'Filter by ' + f.label.toLowerCase() });
      select.appendChild(el('option', { value: '' }, f.all));
      f.values.filter(function (v, at, all) { return v !== '' && v !== '—' && all.indexOf(v) === at; }).sort(function (a, b) {
        return a.localeCompare(b, undefined, { sensitivity: 'base' });
      }).forEach(function (v) {
        select.appendChild(el('option', { value: v }, v));
      });
      find.appendChild(select);
      options.filters.push({ selectId: select.id, key: f.key, list: f.list });
    });
    tools.appendChild(find);
    wrap.parentNode.insertBefore(tools, wrap);
    var empty = el('p', { 'class': 'table-empty-msg', id: prefix + '-empty-msg', role: 'status' }, 'Nothing in this table matches.');
    empty.hidden = true;
    wrap.parentNode.insertBefore(empty, wrap.nextSibling);
    initSortableTable(table.id, prefix + '-search', keys, options);
  }

  function all() { Array.prototype.forEach.call(document.querySelectorAll(selector || 'table.bo-table'), wire); }
  // Now, for the tables that are already on the page, and once more when the
  // whole page is read (a script in the head runs before its tables exist).
  all();
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', all);
}

// A table that asks for the standard by itself (the shared Users page).
if (typeof document !== 'undefined') initAllTables(null, 'table.bo-table[data-table-auto]');
