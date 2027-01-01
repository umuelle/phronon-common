# Changelog — phronon_common

Shared package for the Phronon teaching tools. Consumers pin a **git tag** (see
each tool's CI: `phronon_common @ git+…@vX.Y.Z`), so a change here only reaches a
tool when its pin is deliberately bumped — never implicitly on the next restart.


## 1.136.1 — 1 January 2027

**What the browser journeys found in 1.136.0, which was never activated.**

- Filters and rows per page are as high as the search box again.
- The card of today's session is the dashboard's alone. On Polarity Profiler's
  Data management page the script stopped with an error.
- An action chosen behind "⋯" closes that menu first and leaves the focus on
  "⋯", so a dialog it opened gives the focus back to a button in view.

## 1.136.0 — 1 January 2027

**A pop-out menu on the left, and one modern look for every backoffice**
(owner, 1 January 2027: design I of the Design canvas).

- New masters `backoffice-menu.css` and `backoffice-menu.js`, and the template
  `account_templates/menu.html`. A nav with the class `bo-nav--rail` becomes a
  narrow rail with icons. An entry shows its subpages when the mouse rests on it
  for a moment or the right arrow key is pressed. A button keeps the menu open;
  the browser remembers that under `bo-menu-open`. Below 721 pixels and in
  print the bar at the top stays as it was.
- An open session dated today stands above the list with its code in large type.
  Row actions other than the main one are behind a "More actions" button.
- The typeface is Figtree (SIL Open Font License). `common_assets.py` serves its
  two files beside the sheet (`COMPANIONS`), from the tool's own address. No page
  asks a font service.
- A list wider than its card scrolls sideways under its actions column, which
  stays in view. `bo-nav__mark--tile` puts a dark logo on a white tile.
- A nav without the class looks as before, so a tool can stay on the old bar.
- Tests: `tests/test_backoffice_menu.py`.

## 1.135.0 — 27 December 2026

**`drawBarsAndLine`: a right axis with a fixed top** (owner, 27 December 2026).

- `svg-charts.js`: new options `y2Max`, `y2Step` and `y2Suffix`. Peak Season draws
  the rooms filled with 100, 20 and "%", so the top of the chart always means every
  open room was filled. Without the options the chart draws as before.
- Tests: `tests/test_bars_and_line_chart.py` (a line that peaks at 42 on an axis to 100%).

**`drawLine`: a second measure on a right axis** (owner, 28 December 2026).

- `svg-charts.js`: a series with `axis: 'right'` is drawn on a right axis of its own,
  in that series' colour, with the options `y2Label`, `y2Min`, `y2Max`, `y2Step` and
  `y2Suffix`. Peak Season's outcome simulator draws company value on the left and valley
  health on the right. A chart without such a series draws as before.
- Tests: `tests/test_line_chart_second_axis.py`.

## 1.134.0 — 21 December 2026

**The join sheet's picture can be copied, and a long code stays on one line**
(owner, 21 December 2026).

- `share-card-download.js` adds a **Copy image** button after Download JPG: the
  same picture as a PNG on the clipboard, no file. No template changes; a page in
  another language sets `data-copy-image-label`, `data-copied-label` and
  `data-copy-failed-label` on the download button (Moral Mirror, Decision Room).
  A browser that cannot copy pictures gets no button.
- `share-card.css` sizes the session code by its number of characters and the
  width of the join column. SINGLE0001 broke into SINGLE00 / 01. Codes of up to
  8 characters look as before on a projector; on a phone, in a small window and
  on paper, 6 characters no longer break either.
- The header's buttons wrap, and on a phone stand under the title.
- Tests: `tests/test_share_card_browser.py` (Chromium and WebKit).
- Order: two masters change, so activation asks for each tool's browser journey
  against the release (`server-ops/central_assets_check.py`).

**An audit name for Send results now** (Peak Season, TO DO PS-028). New in
`audit.ACTIONS`: `results_sent_early`, for an educator who sends the results
that "End the game … in 1 hour" held back before the hour is up. Peak Season
writes `class_closed` with `results_sent_now` in its details until this release
is active; its change waits on the Peak-Season branch `session/ps028-audit-name`
and lands after activation (a deploy before then would run Peak Season's tests
on the server against a list without the name). No other tool needs a change.

- Tests: Peak Season's `test_results_an_hour_later.py` reads the audit row
  Send results now writes (on that branch).

**A teaching tool outside the suite** (owner, 17 December 2026): Decision Room,
short questions for the room answered on a phone, replacing the owner's
Mentimeter polls. It uses the commons and is not part of Phronon, as the
Ultimate Case Guide is not. Every addition keeps the running tools as they are.

- `registry`: `ToolIdentity.in_suite` (default True) and `SUITE_TOOLS`, the
  teaching tools that are in the suite. `TEACHING_TOOLS` still holds every
  teaching tool, so every classroom gate holds Decision Room; the hub lists
  `SUITE_TOOLS` only. New entry `decision` (port 8013, decision-room.org,
  `staged_at` new.decision-room.org, `in_suite=False`).
- `machine_facing`: a project outside the suite names no publisher in its
  JSON-LD and no suite in its llms.txt (`OUTSIDE_NOTE`).
- `account_kit.project_names_suite(tool_name)`: False for a content site or a
  project outside the suite; the shared pages leave the suite's name out.
- Tests: `tests/test_outside_the_suite.py`; `tests/test_content_site.py` allows
  the two staged projects.
- Order: the hub is deployed before this release is activated (its card list
  filters on `in_suite`), and Decision Room has a live commit and a candidate
  run on the server (`phronon_common/NEW-TOOL.md` step 10).

## 1.133.0 — 11 December 2026

**The educator's side of Preview the screens is shared** (owner, 11 December 2026;
TO DO FL-167). Drawbridge, Inequality, Layoff, Peak Season and Whiteout show
Participants · Educator · Side by side, each with a copy of the same two scripts
and the same styles. Now they are masters:

- `preview-educator.js` grows the educator's frame (`[data-fit-frame]`) to its page.
- `preview-marks.js` marks on the educator's frame what the step before changed:
  the first match of each selector in `<script type="application/json"
  id="preview-marks">` gets `.preview-changed`. Stricter than the copies: a
  selector the browser refuses is skipped and the other marks still land.
- `backoffice-core.css` has the gallery's styles (view links, the two frames
  side by side, the width buttons over the participant's screen) and the marks: a table row filled yellow, anything else
  outlined only, so white text on a coloured box stays readable.

A tool takes them by naming the two scripts in `config.SHARED_ASSETS_FROM_RELEASE`
and `ops/tool.json`, deleting its copies and its copies of the styles. Until it
does, nothing changes for it: no class here is new to a page that does not use it.

- Tests: `test_preview_marks_browser.py` (Chromium and WebKit, strict CSP; red
  without the skip of a refused selector).

## 1.132.0 — 11 December 2026

**Bulk select takes only the rows on screen** (owner, 11 December 2026). With
25 of 104 rows shown, ticking the header box ticked all 104, and Delete offered
to delete 104. `bulk-select.js` now ticks, counts and sends only the rows a
person sees, and a row loses its tick when another page, a search or a filter
hides it. No tool needs a change.

- Tests: `test_bulk_select_browser.py` (Chromium and WebKit, 104 rows, 25 a
  page); the old script fails it with "Delete 104?".

## 1.131.0 — 4 December 2026

**The view an administrator chose stays after signing out and in** (owner,
4 December 2026: "keep the view"). Until now every completed sign-in set
`educator_view` back to admin view; the kit no longer touches the column at
sign-in, so the view lasts until "Switch to admin view" or "Switch to
educator view" changes it. No tool needs a change.

- Tests: `test_account_kit.py::test_the_view_outlasts_signing_out_and_in`
  replaces `test_a_new_sign_in_starts_in_admin_view` (it goes red if the reset
  comes back).

**The Users page says the invitation went** (owner, 4 December 2026: "it doesn't
really confirm that the email was sent"). After "Add account" the message read
"A link to set a password is on its way", although it only appears once the
mail server has taken the mail. It now reads "The account was created and the
mail with a link to set a password was sent. The link is valid for 72 hours."
The message for a failed send is unchanged.

- Tests: `test_users_kit.py` checks the new sentence on the page after an
  invitation (it went red against the old wording).


## 1.130.0 — 4 December 2026

**An administrator's educator view** (owner, 4 December 2026: "add an option for
the admin to switch to educator view … with blue nav bar, without all the
functions only available to admins, but with an option to switch to admin
view"). New `phronon_common.view_as`: `apply(row)` turns an administrator whose
`educator_view` column is 1 into an educator (role in the tool's own spelling,
`real_role` and `educator_view` kept on the row); `real_role(row)` reads the
account's own role.

- The account kit offers `POST /backoffice/view` (`view` = educator | admin)
  when the tool names the column (`AccountTables.view_column`, default None:
  no route, and the kit never names the column). Only an administrator may
  switch; the view lasts until switched back, and every completed sign-in
  (password, code, passkey) sets it back to admin view.
- Two-factor stays required of an administrator in either view: the kit reads
  `view_as.real_role` wherever the role decides it (account page, enrolment,
  switching it off, the gate).
- `account_kit/view_switch.html`: the navigation bar's macro,
  `{{ view_switch(account, csrf_token) }}`: "Switch to educator view" or
  "Switch to admin view" for an administrator, nothing for an educator.
- Tests: `test_account_kit.py` (the switch, who may use it, the reset at
  sign-in, two-factor in educator view, the macro).
- `testing/educator_view.py`: `assert_the_educator_view` for each tool's own
  suite (the bar, the dashboard's sessions and its Educator column, the Users
  page refused, the way back), with `make_account`, `signed_in` and
  `read_view`.

## 1.129.0 — 4 December 2026

**The sign-in returns to the page asked for** (owner, 3 December 2026: "make
links from session codes to the respective session details in the respective
educator backoffices"). The hub's dashboard links each session to
`/backoffice/login?next=<its page>`.

- `account_kit.return_path(value)` accepts a page of the tool's backoffice only:
  `/backoffice/` followed by letters, digits, "-", "_" and "/", at most 200
  characters, no "//", and none of the sign-in, sign-out and code pages.
  Anything else is dropped, so the address cannot lead to another site.
- The sign-in page hands it to the tool's form as `next` (a hidden field each
  tool's `backoffice/login.html` carries); a browser already signed in goes
  straight there. The password step, the code step (the return address rides
  on `/backoffice/verify?next=`) and the passkey step (`passkeys.js` sends it)
  all land on it. A temporary password and the two-factor enrolment still come
  first.

**The fleet's report page in `pdf-report.js`** (owner, 1 December 2026, TO DO
FL-165: every PDF the tools make gets a cover with its homepage's look, the
same headings, footer and page numbers, and A4 portrait).

- `PhrononPdf.report({ frame: true })`: A4 portrait, 16 mm at the sides and the
  top, the bottom 18 mm for the footer.
- `r.cover(o)`: the page in `o.ground`, `o.art(box)` for the tool's own picture
  (the same box in every report), then the same title block: `o.tool`,
  `o.kind`, a rule, `o.lines`, `o.note`, and the site line (`o.siteLine` for a
  report in another language; `o.width` keeps the text off a full-page picture).
- `r.heading(t, o)`: a section's title (level 1) or a heading with a rule.
- `r.footer(o)`: a rule, the tool's line and the page as "3 / 12" on every page
  after the cover (`to: -1` leaves a back cover out), `o.note` above them.
- Nothing a report uses today changes: without `frame` a report is laid out as
  before, so each tool moves onto the frame with its own deploy.

## 1.128.1 — 3 December 2026

1.128.0 was published on the server and never activated: its matrix stopped on the
passkey browser test, which read the page during the reload that follows an added
passkey. 1.128.1 is the same code; that test now reads again when the page reloads.
What 1.128.0 brings is below.

## 1.128.0 — 3 December 2026 (published, never active)

**The hub adds an educator in chosen tools and switches accounts off or on**
(owner, 3 December 2026: "add a function to create new users and then decide
if they get access to only one, only a few, or all tools. Do this for educator
accounts only"; and "also directly build the other half of step 2 now").
TO DO FL-157, step 2.

- `users_kit.build_hub_accounts_router` answers three POSTs beside its list,
  each only to the tool's own provisioning secret:
  `POST /api/internal/accounts` `{email, name, by}` makes an EDUCATOR account
  and mails its own link (72 hours), or answers `exists` with the account's
  state and changes nothing; `POST /api/internal/accounts/deactivate` and
  `/activate` `{email, by}`. Each is in the tool's audit trail under `by`.
- `users_kit._Actions`: the link, a new account, switching off and on, ONE copy
  shared by the Users page's buttons and the hub, so the page's rules hold on
  both (the last active administrator stays; switching off ends the sign-ins
  and spends the links; a link is stored only once its mail went).
- `csrf.INTERNAL_PREFIX`: the shared CSRF check leaves `/api/internal/` alone.
  Those addresses answer only a secret in a header and nginx keeps them off the
  internet; the hub has no page token to send.
- `testing.hub_accounts.assert_the_hub_manages_accounts` and
  `forget_made_account`: what each tool's own suite asks of the three POSTs.
- `provisioning`: the `provision-account` contract (`ProvisionRequest`,
  `parse_request`) is gone; only Drawbridge had an adapter and nothing called
  it. The module keeps the secret guard.

## 1.127.0 — 3 December 2026

**The table controls look like a part of the page** (owner, 3 December 2026,
an hour after 1.126.0, with screenshots of the Users page in Whiteout and
Controversy Generator: "the filtering is ugly. make it like the filtering for
items in controversygenerator").

- `dashboard-table.js`, `initAllTables`: the controls stand in two rows above
  the table: "Show: [25] per page" with "Showing 1–25 of 82" and the pager,
  then the search field with the filters beside it, all of one height. A
  filter's first entry reads "All roles", "All statuses" (`data-filter-all`
  on the header says it otherwise). The line "Click a column header to sort."
  is gone; the arrows say it.
- `backoffice-core.css`: `.table-tools`, every measure of those fields under
  two classes. In 1.126.0 the filters had borrowed `.table-page-size`, which
  sets no width, so a tool's bare `select { width: 100% }` made each one a
  line of its own across the page.
- A column whose cells hold a list filters by any one entry:
  `<th data-filter="list">` (comma-separated cells; a post's keywords in The
  Ultimate Case Guide).
- The shared Users page: a header that sorts and the date of the last login
  stay on one line.
- `tests/test_tables_default_browser.py` measures the row in Chromium and
  WebKit under a tool sheet that says `select { width: 100% }`.


## 1.126.0 — 3 December 2026

**Search, sorting, filters and rows per page are the default for every
back-office table** (owner, 3 December 2026: the Usage, Users and Subscribers
pages of The Ultimate Case Guide had none of them, "like all other projects"
have; "whenever we do any project that uses phronon commons, this should be
the default for all tables").

- `dashboard-table.js`: `initAllTables()` gives every `table.bo-table` of a
  back office a search field, headers that sort, filters (`<th data-filter>`)
  and a choice of rows per page. It builds the controls itself and calls the
  same `initSortableTable`, so there is one engine. A tool switches it on with
  one line in its `static/js/dashboard-table-local.js`. Written in The
  Ultimate Case Guide and moved here.
- **The shared Users page has its controls back in every tool.** They were
  lost in the teaching tools on 14 November, when the page moved into the
  package: each tool's script still called `initSortableTable('users-table',
  'users-search', …)` and the shared template had no field of that name, so
  the call did nothing and nobody noticed. `account_templates/users.html` now
  marks its table `data-table-auto`, names Role and Status as filters, and
  loads the engine itself; the engine wires such a table when the page has
  loaded. No tool has to change. A table is wired once: a tool's older call
  for the same table finds it done and leaves it.
- `backoffice-core.css`: fallback rules for a header that sorts (the arrows,
  the focus ring, and no line break: "Signed up" broke into two lines the
  moment it was sorted). Inside `:where()`, so a tool's own rules win.
- `NEW-TOOL.md`: the table standard is the default for a new project;
  `server-ops/new_tool.py` scaffolds it switched on, and
  `server-ops/fleet_table_controls_check.py` warns at every deploy, without
  stopping it, about a table that has no controls.
- `tests/test_tables_default_browser.py` drives the real engine in Chromium
  and WebKit: the Users table with no call of the tool's own, with an older
  call before or after, and with the engine loaded twice.


## 1.125.0 — 1 December 2026

**A passkey is remembered from the moment it is added** (owner, 1 December
2026: he added a passkey on a site's new address and still got the password
form, where every other project showed him the passkey button).

- `passkeys.js`: a successful "Add a passkey" sets the marker
  `phronon-passkey-signin` in that browser, as a passkey sign-in always did,
  so the sign-in page shows the passkey first at the next visit. A cancelled
  prompt or a refused password sets nothing
  (`tests/test_passkey_marker_when_added.py`, Chromium and WebKit). The row of
  the marker in every project's cookie table says "after you add a passkey in
  this browser or sign in with one" (changed in the eleven notices the same day).
- `account_kit.project_kind(tool_name)`: the registry's kind of a project, by
  its display name. A content site (kind "content") gets, on the shared pages:
  the Users page without the "Sessions" column and the sentences about
  accounts that own sessions; its second role shown as "Author" (stored role
  unchanged, `users_kit.second_role`); Manage account without the sentence that
  names the suite (`account_kit.names_suite`). Nothing changes for a teaching
  tool or the hub.
- `backoffice-core.css`: the layout of the shared Users page (fields of a card
  side by side, the select, the small heading, the role badges, the tick-box
  column, the bulk bar) as rules of no specificity (`:where`), so every
  project's own rules still win and a project scaffolded without them, as The
  Ultimate Case Guide was, gets the standard page.


## 1.124.0 — 1 December 2026

**The Ultimate Case Guide is live at its domain** (owner's switch, 1 December
2026). One line: the `caseguide` entry of `registry` loses
`staged_at="new.ultimatecaseguide.org"`, so `live_domain` and `live_url` are
ultimatecaseguide.org, and `hosts.trusted_hosts("caseguide")` lists the domain
and www. `staged_at` itself stays for the next site that is moved. Nothing
changes for the ten other projects.


## 1.123.0 — 1 December 2026

**A content site joins the fleet** (owner, 1 December 2026): The Ultimate Case
Guide, the companion site of a book, with pages, a blog, a newsletter and a
back office for its two authors, and without sessions or participants. Nothing
its visitors and subscribers see names the suite. Every addition is a
parameter whose default keeps the ten running tools as they are.

- `registry`: `ToolIdentity.kind`, one of `KINDS` ("teaching", the default;
  "hub"; "content"). `TEACHING_TOOLS` is derived from it (it was "everything
  but the hub"), so the classroom gates pass over a content site as they pass
  over the hub. `display_names()` lists every brand but the hub's, the content
  site's included. New entry `caseguide` (port 8012, ultimatecaseguide.org).
- `emails`: `branded_html(..., suite_line=True, header_background=...)`; the
  seven account mails (`*_bodies`, `send_*`, `build_password_reset_message`)
  take `suite_line` and leave the closing "Part of Phronon" line out of the
  plain text and the HTML when it is False; `list_unsubscribe_headers(url)`
  and `_multipart(..., headers=)` for a mailing-list mail's one-click
  unsubscribe (RFC 8058).
- `legal_content` / `legal_templates`: optional notice fields
  `has_participants` (default true) and `terms_body`. With
  `has_participants: false` the pages leave out what is said to and about
  participants and educators (the controller split, the terms' classroom
  sections, the audit paragraph's wording), and `terms_body` is the site's own
  terms between the shared scope and liability clauses. English notices only
  so far. `legal.css` no longer names the package in its comment (it is served
  to every visitor).
- `audit.ACTIONS`: `post_created`, `post_edited`, `post_published`,
  `post_unpublished`, `post_deleted`, `post_send_requested`,
  `subscriber_edited`, `subscriber_deleted`, `question_handled`,
  `question_deleted`.
- `registry`: `ToolIdentity.staged_at`, the name under its domain at which a
  project is served while the domain still points elsewhere, with `live_domain`
  and `live_url`; `hosts.trusted_hosts` then accepts that name in place of the
  domain and www. Set for `caseguide` (`new.ultimatecaseguide.org`) until the
  owner switches the domain.
- Tests: `tests/test_content_site.py`.


## 1.122.0 — 25 November 2026

**Settings are switches** (owner, 25 November 2026): `backoffice-core.css` has
`bo-settings`, `bo-setting` and `bo-switch`, one look for every setting that is
on or off in an educator backoffice, and one look for the tick boxes that stay
(rows marked in a table, picks from a list, confirmations). The test session's
legend is 1rem, as large as the setting under it. Only a stylesheet changes:
an assets-only release. The markup is in `NEW-TOOL.md`.


## 1.121.0 — 24 November 2026

**Legal pages: the tab shows the tool's short name** (owner, 24 November
2026, FL-163). `<document> — <tool>` now takes the tool's name from the
registry's `short_name`, so Whiteout's legal pages read "— Whiteout" in the tab
while the page text keeps "Whiteout Exercise". A tool the registry does not
know (Moral Mirror's Decision Room door) keeps the notice's own name.


## 1.120.0 — 24 November 2026

**`rank-list.css`: one row layout for every drag-and-drop ranking list** (owner,
24 November 2026). Description on the left, the move-up / move-down buttons
from `rank-a11y.js`, and the six dots to drag by on the right, close together
and close to the border. A tool keeps its own row styling and adds `.rank-row`
to the row, `.rank-row__text` to the description and `.rank-handle` to the
dots; the markup contract is in the sheet's first comment. New master (so
`shared_assets.py` changes and no existing master does); Layoff, Moral Mirror
and Whiteout adopt it.


## 1.119.0 — 23 November 2026

**Messages read like a chat** (owner, 23 November 2026): your own messages
lean right and the others' left, and the educator's messages are light red
(`--ph-msg-educator`, `.ph-messages__item--educator`, set by `messages.js`
for sender 0). Pinned by `tests/test_messages_browser.py`.

**`drawBarsAndLine`: stacked bars on the left axis, one line on a right axis**
(owner, 23 November 2026). Two measures of the same categories in different
units, such as room nights sold by price band and the average price per night
in Peak Season. Both axes start at zero; the line, its dots, the right axis
numbers and its title share one colour; segments and dots carry their values
as tooltips, tall segments print them. Peak Season draws its own copy until
this release is live and then switches. Pinned by
`tests/test_bars_and_line_chart.py` (Chromium).

## 1.118.0 — 23 November 2026

**A click on a tab brings the tab strip to the top of the window** (owner,
23 November 2026: what Layoff's results page did, now in every tool). A click
or a key in `tabs.js` scrolls the strip up until it sits just under the sticky
bar, so the section above it leaves the screen and the panel starts right
below the tabs. The scroll is smooth, and immediate for a reader whose system
asks for less motion. The first opening and `PhrononTabs.show()` do not
scroll, so a page that restores its scroll position after its refresh keeps
it. Layoff's own `onShow` scroll goes once this release is live. Pinned by
`tests/test_tabs_browser.py` (Chromium and WebKit).

## 1.117.1 — 23 November 2026

**The tab link rule in `backoffice-core.css` reads `.tabs__nav a.tabs__tab`.**
1.117.0 wrote it as `a.tabs__tab`, the very rule Layoff's own sheet carries
until it loads `tabs.js`, and Layoff's test refuses a sheet that repeats the
shared one, so the release gate held 1.117.0 back. Same effect on the page.

## 1.117.0 — 22 November 2026

**One tab strip for the fleet (TO DO FL-161, 22 November 2026).** `tabs.js`,
a new shared file served from the release, runs every `.tabs__nav`: each tab
is a link to `?tab=<name>` (a right-click opens it in a new window, owner,
22 November 2026), a plain click switches in place and writes the address,
and the tab to open on is the address's, else `#name`, else the one this
window remembers (`data-tab-store`), else `data-tab-default`. Each tab names
its panel with `aria-controls`; a panel is shown with `hidden` and `.active`.
`PhrononTabs.onShow` / `show` / `current` let a page add its own (chart
loading, a scroll). `backoffice-core.css` gains `a.tabs__tab` (no underline)
and `[role="tabpanel"][hidden]`. Seven tools replace their own copies with it
once this release is live. Pinned by `tests/test_tabs_browser.py` (Chromium
and WebKit).


## 1.116.0 — 22 November 2026

**A reference line in line charts (owner, 22 November 2026).** `drawLine`
takes `reference: true` on a series: a thin dotted line drawn beneath the
other lines, with no dots and no numbers on it, and a dotted mark in the
legend. Layoff draws the whole class this way behind its demographic
segments. Pinned by `tests/test_line_chart_reference_series.py` (Chromium).

## 1.115.0 — 22 November 2026

**Messages inside a session (owner, 22 November 2026; TO DO FL-160).** The
teams and the educator write to each other during a session: to everyone in
the team's room, to one other team of that room, or to the educator; the
educator also to every room at once. `messages.py` holds the rules (who may
write to whom, what a team sees: `may_see`, and the same rule as SQL), the
storage in each tool's own `messages` table (`CREATE_TABLE` is the contract),
a limit of six messages in thirty seconds per team, the educator's Hide and
Show again, and the shape a page draws. `account_templates/messages.html`
holds the panel (`messages_panel`), `messages.js` keeps it current, shows a
short pop-up when a message from somebody else arrives and keeps what is
being typed across the page's own reloads, `messages.css` its look. The
panel's words are in the fleet's ten languages (`messages_words/`; AI
translations, not yet read by native speakers). The audit list gains
`message_hidden`, `message_shown`, `class_messages_off` and
`class_messages_on`. Peak Season is the first tool to use it.


## 1.114.0 — 21 November 2026

**One head for every session page (owner, 21 November 2026).**
`account_templates/session_head.html` holds the macro `session_head`: the
session's code in a box that is one link to the join sheet (new tab, the words
"Join sheet" inside), the session's name as the headline with its states, then
the calling tool's own lines of facts. Every tool's session page calls it
(`{% from "account_kit/session_head.html" import session_head %}`), so the head
is one piece of code. Until now eight tools had the code as the headline and
the name in a line of facts, and Peak Season the reverse with a small code
chip; the owner chose the name as the headline and a large code.
`backoffice-core.css` gains the head (`.bo-session-head`, `.bo-session-code`,
`.bo-session-title`), the three states every tool has
(`.state-badge--open`, `--closed`, `--sample`) and the tab row of a session
page (`.tabs-row`, `.tabs-row__actions`), which three tools carried as copies.

**Every tool takes the shared styles and scripts from the release (TO DO
FL-069, done).** Peak Season piloted it since 1.106.0; from this release the
eight older teaching tools and the hub work the same way and hold no copies.
Two things in the package made that possible:

- `security_headers.PUBLIC_PREFIXES` names `/common/`. Under the fleet's public
  list the address was private, so a shared file went out with `no-store` and
  was fetched again with every page; Peak Season, which does not use that
  list, had not shown it.
- `shared_assets.master_for_copy("static/js/passkeys.js")` answers the master
  behind the place a copy had, for the tools' own tests.

A code release (a template the services load, two Python modules).


## 1.113.0 — 21 November 2026

**The backoffice's look, direction A (owner, 21 November 2026).** The owner
found the educator pages stiff and dated and chose the first of three
mock-ups, a quiet refresh: the same bar, the same page shape and the same
words, drawn more calmly. Only `backoffice-core.css` and `backoffice-nav.css`
change; no template and no Python does.

- Palette: a lighter page (`--bo-bg`), cooler lines, larger radii, a hairline
  ring where cards had a shadow. `--bo-primary` stays the ink a tool's own
  headings and links use; the action colour has its own token, `--bo-accent`
  (`#2456a6`), for a page's main button, the open tab and the quick-start mark.
- The bar: each link is a pill and the page it shows is the filled one. Navy
  for an educator and dark red for an administrator are unchanged, and so is
  the 58px height. "Manage account" and "Sign out" are 27px tall (they were
  under 24px).
- Tables: headers and field labels in normal case, a thinner line between
  rows, session names dark and bold. In a row the main action is outlined and
  Archive and Delete are words (Delete in red).
- States are a coloured dot and a word in normal case; code chips are bold.
- The quick-start guide has no left edge of its own.

The tools' own sheets still say "uppercase" for table headers and labels; the
shared sheet, which loads last, now says otherwise in so many words. An
assets-only release: the eight teaching tools and the hub that hold copies
carry the new ones from their next deploy; Peak Season reads the masters from
the release.


## 1.112.0 — 20 November 2026

**A refused form is explained (owner, 20 November 2026).** A form sent after
the sign-in had ended (an administrator's lasts three hours), or from a page
open longer than its token lives, was answered with a bare "403 Forbidden.
CSRF validation failed" in five tools and a raw JSON line or a 400 in the
others: it read as a breakdown and did not say that nothing was changed.
`csrf.refusal(request, signed_in=...)` is the one answer now: a backoffice form
after the sign-in ended goes to the sign-in page with "Your sign-in had ended,
so nothing was changed. Sign in, then do it again." (`?msg=signed_out`); a stale
sign-in, code or reset form goes back to the sign-in page with "That page was
open too long" (`?msg=form_expired`); any other form gets a short page, "This
page has expired. Nothing was changed.", with a link back to the page it came
from (same site only); a script still gets JSON, now with `signed_out`.
`account_kit.ACCOUNT_MESSAGES` carries the two notes.

Each tool turns it on, so this release changes no running tool by itself:
`CSRFMiddleware(..., explain_refusals=True)`; `csrf.FormExpired`, raised where a
tool checks tokens itself, with `csrf.install_refusal_handler(app, signed_in)`;
`AccountKit(explain_refusals=True)`, under which the kit and the Users page
raise `FormExpired` instead of the 400 "Bad CSRF token"
(`account_kit.csrf_refusal`) and send a form that arrives signed out to the
sign-in page with the note (`account_kit.signed_out_answer`; signing out while
signed out keeps the tool's plain answer). The test kit's
`testing.account_kit.assert_form_refused` recognises every shape of it.

## 1.111.0 — 20 November 2026

**The hub can read a tool's account list (TO DO FL-157, step 1).**
`users_kit.build_hub_accounts_router(users, tool)` is a second router with one
read-only address, `GET /api/internal/accounts` (`HUB_ACCOUNTS_URL`), which
answers only a caller with that tool's provisioning secret
(`provisioning.require_internal_secret`). Per account: `email`, `name`, `role`
("admin" or "educator", however the tool spells it), `active`, `two_factor`,
`last_sign_in`, `sessions` (`HUB_ACCOUNT_FIELDS`). The query names its columns,
so no hash or secret is read for it; a failed read answers 500 and is logged
with its traceback. A tool mounts it beside its Users page; nothing is mounted
by itself, so a tool on this release that does not mount it is unchanged.
`users_kit.role_name` is the page's role spelling as a module function. The
test kit gains `testing.hub_accounts.assert_the_hub_reads_accounts`, which each
tool's own suite calls. The Phronon hub's Users page reads the route.

**The test-mail stamp is read in one place (TO DO FL-156).** With
`PHRONON_MAIL_STAMP_DIR` set (every test run a deploy starts), `full_set_due`
reads only that folder's stamp; the stamp beside the code, read as well since
1.105.0 for the days the stamp moved, no longer counts. Without the variable
(the Mac, CI, a hand-run script) the stamp is beside the code, as before.

**The package ships its type marker.** `py.typed` is in the wheel, so a type
checker reads an installed `phronon_common` as typed. Without it, Moral
Mirror's and Drawbridge's `tests/test_typed_interfaces.py` (in every tool
since 19 November 2026) failed in the release rehearsal and in CI, where the
package is installed, while passing beside the sources.

**The hub signs in at the fleet's addresses (Phronon PH-007, 19 November
2026).** `registry.ToolIdentity.login_path` and `dashboard_path` answer
`BACKOFFICE_LOGIN` and `BACKOFFICE_DASHBOARD` for every tool, the hub included;
`HUB_LOGIN` and `HUB_DASHBOARD` are gone (nothing on the server read them; the
Mac's deploy checks read the sibling checkout). The hub mounts the account kit
since that day and forwards its old `/admin` addresses. A comment in
`shared_assets.py` names what the hub now carries.


## 1.110.0 — 14 November 2026

**Every module of the package passes the type checker (TO DO FL-112).**
`common_assets` joined `TYPED` in `tests/test_typed_interfaces.py`, the last
module outside it. Annotations only: `install()` takes `app` and `templates`
as `Any`, and its `/common/<release>/<master>` route is annotated to return a
`Response`, with `response_model=None` so FastAPI builds the same route it
derived from the unannotated function. No behaviour changes.


## 1.109.0 — 14 November 2026

**The shared copy of the card texts is gone (TO DO FL-134, second half).**
`registry.PRESENTATIONS` is removed: every tool reads its own
`presentation.json` through `registry.presentation_from_file` since 1.108.0,
and the hub its checked copies. `tests/test_orgsim_card.py` moved to
OrgDesignSim, which owns that text now; `tests/test_presentation_file.py`
tests the loader on a made-up card and holds that the copy stays gone. No
behaviour changes: no running code read the copy.


## 1.108.0 — 13 November 2026

**Seventeen more modules pass the type checker (TO DO FL-112).** `access_log`,
`account`, `adminroutes`, `demographics`, `emails`, `exports`,
`frontend_assets`, `join_sheet`, `legal`, `legal_conf`, `log_privacy`,
`machine_facing`, `mail_diagnostics`, `passkeys`, `provisioning`,
`shared_assets` and `undefined_names` joined `TYPED` in
`tests/test_typed_interfaces.py`. Annotations only: no behaviour changes.
`frontend_assets.install` now passes `response_model=None` for its
`/frontend/...` route, which is what FastAPI derived from the unannotated
endpoint before (checked by comparing the route FastAPI builds, before and
after).

**The legal pages take nothing from the address.** The routes' `doc` and
`lang` were default arguments, which FastAPI read as query parameters:
`/privacy?doc=terms` served the terms and `/privacy?doc=nope` answered 500 in
every tool. Found by the annotations above; `tests/test_legal.py` holds it.

**A tool's card text comes from its own file (TO DO FL-134, first half).**
`registry.presentation_from_file(path, key)` reads `presentation.json` from
the tool's folder. `PRESENTATIONS` stays until every tool reads its own file,
then leaves in a later release. The hub keeps checked copies
(`server-ops/fleet_files.py`). A test now refuses any runtime module that
imports the test kit, which `release_gate.py` counts as non-runtime.

## 1.107.0 — 13 November 2026

**Cleanup release (FL-144, FL-098, FL-131; the owner's "do all of these").**
- The footer: `design-tokens.css` no longer paints `.ph-footer` a pale band,
  and `backoffice-core.css` stretches the footer across a sign-in page
  (`.bo-body--login > .ph-footer`). The tools' own sheets drop the lines that
  took the band off; their dark pages keep their own text colours.
- `chart-table.js` is retired: no tool uses Chart.js any more. Its
  `.chart-data` rules stay, for the chart engine's data tables.
- The daily full-mail-set stamp is written to the folder named by
  `PHRONON_MAIL_STAMP_DIR` when set (deploy.sh: `/var/lib/phronon-mail/<key>`,
  writable by the tool's service user), by replacing the file; the old stamp
  beside the code still counts until the folder has one.
- The package stays Python 3.10-compatible: the server's alert job imports
  `registry` with Ubuntu's 3.10 (TO DO FL-097).

## 1.106.0 — 13 November 2026

**A tool may serve the shared styles and scripts from the release it runs
(FL-069, pilot in Peak Season, the owner's go).** New `common_assets`:
`install(app, templates, [masters])` links each listed master at
`/common/<release>/<master>` (templates unchanged: `asset()` returns the new
address) and answers it from the release folder the process loaded, or from a
published release beside it, cached for a year. Only listed masters by name;
no request path reaches the file system. No tool changes behaviour with this
release; Peak Season opts in with its next deploy. The test kit's
`ThePageIsActuallyStyled` reads a master where the tool holds no copy.
## 1.105.0 — 13 November 2026

**One shared database module (`database`, FL-113).** A tool's pool and query
helpers, built from the strictest copy of each piece in the ten `db.py`
files: a request waits up to ten seconds for a free connection, a connection
is revived if MySQL restarted, every connection runs in UTC and utf8mb4, a
failed write is rolled back, a transaction is opened with
`start_transaction()` (all or nothing also where the tool runs with
autocommit on), and every connection goes back in a `finally`. `insert`
answers the new row's id and `write` the rows changed; `transaction`,
`in_transaction` (a callback with a cursor) and `named_lock` (GET_LOCK) come
with it. The settings are read at the first query, from
`DatabaseSettings.from_env`, which reads `DB_HOST` like every tool (Controversy
Generator's fixed `localhost` goes when it adopts this). A tool chooses its
pool's name and size, its collation and `autocommit`, and keeps its own
function names on top. Drawbridge adopts it first; nothing changes for a tool
until it does. New optional dependency group `db` (mysql-connector-python,
which every tool already pins).

## 1.104.0 — 13 November 2026

**The notices say what a rate limit holds in memory (FL-150, the owner's
wording).** Since 1.103.0 "Mail me my deletion link" also counts per
recipient, on a one-way digest of the address. The privacy notice's two
places that said only IP addresses are held (`_security.html`,
`_logging.html`) now read, in English: "IP addresses, and a one-way digest of
an e-mail address that asked for a deletion link, are processed for
rate-limiting; they are held in memory only, for at most an hour, and never
written to the database", and the same in German. Each tool moves its
`notice_version` with the deploy that follows this release.

## 1.103.0 — 13 November 2026

**The Users page (FL-148).** A delete takes the account's passkeys, its
pending links and the account in ONE transaction: where another table of the
tool refuses the delete, or the account is the last administrator, nothing
changes (until now the account stayed without its passkeys and links). A bulk
"Send link" counts mails the server refused apart from the skipped accounts
and says so in the error box (`FAILED_NOTE`; `failed=` in the address).

**The ask-again rule is the only behaviour (FL-129).** `AccountKit.ask_again`
is gone: the password is asked again before a passkey is added, the
authenticator replaced or two-factor switched off, and the account's own
passkey signs in while wrong passwords have locked it, in every tool. No tool
has passed the field since 13 November 2026.

**Limits (FL-130).** "Mail me my deletion link" is limited per recipient as
well as per sender: three requests for one address an hour, whoever asks
(`withdrawal_kit.LINK_RECIPIENT_LIMIT`); over it the page answers as always
and nothing is mailed. `RateLimitMiddleware(locales=...)` sets a leading
language prefix aside when it keys the count, so the language versions of one
page share one allowance; without it every path counts on its own, as before.


The registry keeps two language lists (owner, 13 November 2026, FL-135
decision 23). `ToolIdentity.locales` is the languages a tool's legal notices
are published in, as `server-ops/tool_registry_check.py` already read it; the
new `participant_locales` is the languages its participant pages speak, and
defaults to `locales`. Layoff and Moral Mirror speak ten. Nothing in a tool
reads the new field, so no tool needs a pin bump for it.

## 1.102.0 — 2026-11-13

The password-again rule is on by default (TO DO FL-129), and the Users page
learns two things Moral Mirror needs.

- **`AccountKit.ask_again` defaults to `True`.** All ten tools had set it (the
  hub has the rule in its own code), so a tool no longer says so. `False` still
  turns the rule off, so that a live commit which says it is not broken by this
  release; the field goes in the release after the last tool has dropped its
  `ask_again=True` line.
- **`UsersKit.confirm_attribute` and `extra_scripts`.** A button on the Users
  page asks before it acts through the attribute the tool's own script reads:
  `data-confirm` (static/js/actions.js, the fleet's) or `data-confirm-submit`
  (Moral Mirror's confirm-submit.js, which has no actions.js). Without this a
  Delete there would have acted without asking. `extra_scripts` names scripts
  the page loads besides bulk-select.js. Defaults leave a tool that sets
  neither unchanged.
- Inequality and Moral Mirror mount the page (their own had the faults the
  review found; Moral Mirror's delete and Inequality's removed an account's
  sessions with the participants' data).

## 1.101.0 — 2026-11-12

One Users page for the fleet (TO DO FL-133, from the fleet review of
11 November 2026). New code only: a tool that does not mount it is unchanged.

- **`users_kit`**: the page on which an administrator manages the other
  accounts, built on a tool's `AccountKit`. `UsersKit(account=…,
  session_counts=…)`, `build_users_router(…)`; templates
  `account_kit/users.html` and `account_kit/user_edit.html`. The rules are the
  owner's of 12 November 2026:
  1. a new account gets a mailed link and sets its own password (72 hours,
     can be sent again); nobody types a password for somebody else;
  2. an account that owns sessions cannot be deleted, only deactivated;
  3. the last active administrator cannot be deactivated, demoted or deleted
     (a condition of the UPDATE or DELETE itself), and nobody does any of the
     three to their own account;
  4. a new address or role ends the account's sessions, spends its
     outstanding links and tells the address it had;
  5. no "set a password": the page sends a link, and a deactivated account
     gets none;
  6. several at once: deactivate or send links, no delete.
  A link is stored only once the mail server has taken its mail. A successful
  POST answers with a redirect, so a reload repeats nothing. Every handler
  checks the administrator's role itself.
- **Two mails** in `emails.py`: `send_account_invitation` (the link for a new
  account) and `send_account_change_notice` (to the address an account had
  when an administrator changed its address or role). A tool that mounts the
  page wraps both in its mail module and adds a sample of each.
- **`testing/manage_account.py`**: the check that the two-factor reset button
  asks before acting reads the shared Users page where a tool has none of its
  own.
- **No inline styles in the account pages** (FL-147). Five `style=`
  attributes in `account.html`, `two_factor.html`, `two_factor_verify.html`
  and `account_confirm_email.html` are classes now (`.required`, and the new
  `.tfa-after-form` in `two-factor.css` and `.bo-form-card--narrow` in
  `backoffice-core.css`). A page that allows no inline styles dropped them:
  on Peak Season the star at two password fields was not red, two notes sat
  closer to their form and the confirmation card was full width. Nine tools
  take the two sheets' copies with their next deploy; a test refuses a
  `style=` attribute or an inline handler in `account_templates/`.
- Peak Season mounts the page first; it had none. The other eight keep their
  own until each is moved over (FL-133).
- Tests: `tests/test_users_kit.py`, one per rule and one per fault the review
  found in the eight pages (an educator reaching the list, a link for a
  deactivated or unknown account, an empty address, audit rows for actions
  that did not happen, a delete that takes sessions along).


## 1.100.0 — 2026-11-12

A change to how an account signs in asks for its password again (TO DO FL-129,
from the fleet review of 11 November 2026). Behind a switch: a tool that has
not set it behaves as under 1.99.0.

- **`AccountKit.ask_again`** (default `False`). With it on:
  - adding a passkey (`POST /backoffice/passkeys/options`), replacing the
    authenticator and switching two-factor off each need the account's current
    password, as the address change always has. An open session was enough
    until now, and a passkey is both factors, so a laptop left signed in could
    be turned into lasting access. A first authenticator needs no password
    again. Ten tries in fifteen minutes per account; a refusal is audited as
    `sign_in_change_refused` (new in `audit.py`), with the change it was for.
  - the account's own passkey signs in while wrong passwords have locked the
    account. Refused up front, it let anyone who knew the address keep its
    holder out. A passkey that does not verify on a locked account is still
    answered "locked" and counts no further.
  - `account.html` and `two_factor.html` show the password field for these
    three steps, and the replacement's button says "Replace the authenticator".
- **Why a switch.** A release is verified against every tool's live commit, and
  each tool's own tests add a passkey and replace an authenticator without a
  password. A tool sets `ask_again=True` in the deploy that also carries its
  tests for it. Peak Season does first. The default becomes `True`, and the
  field goes, once all ten have.
- **`passkeys.js`** sends the value of `[data-passkey-password]` with the
  request for the challenge and empties the field; without such a field it
  behaves as before. **`two-factor.css`** styles the password field. Every tool
  takes both copies with its next deploy.
- Tests: six in `tests/test_account_kit.py` (an open session alone cannot add a
  passkey, replace the authenticator or switch two-factor off; a first
  authenticator needs no password; the password cannot be guessed there; a
  tool without the switch behaves as before), and the locked-account test now
  expects the passkey to sign in.
- **Registry: OrgDesignSim's card describes the design game** (OD-012,
  committed on 12 November 2026 and carried by this release): six simulated
  months, about 20 minutes, levels and spans of control. The hub's card,
  OrgDesignSim's /about and its llms.txt show the new text once the release
  is active.


## 1.99.0 — 2026-11-10

Peak Season joins the fleet as its tenth property, and the chart engine draws
on a page that allows no inline styles.

- **Peak Season in the registry**: its identity (`peakseason`,
  peak-season.org, port 8011, repository `peak-season`) and what it says about
  itself (`PRESENTATIONS`), from which the hub builds its card and the tool
  its `/about`, `/llms.txt` and schema.org block. A commons simulation: teams
  each run a hotel in a mountain valley they share.
- **`svg-charts.js` sets a chart's styles through the element** and no longer
  writes a `style` attribute. A page whose Content-Security-Policy has
  `style-src 'self'` (Peak Season's, the first in the fleet) refuses that
  attribute, also when a script sets it, and logs an error for every chart;
  the browser journey fails a tool for a console error. The element carries
  the same declarations as before, so the tools that allow inline styles see
  no difference, and the PNG export, which copies the element, is unchanged.
  `tests/test_chart_engine_under_a_strict_style_policy.py` draws under the
  strict policy in Chromium and WebKit; it fails with the old engine. Every
  tool that carries the engine takes the new copy with its next deploy.


## 1.98.0 — 2026-10-29

OrgDesignSim's hub card describes the game a session starts in, nine more
modules are type-checked (which found a 500 on the deletion pages), and
the test helper `split_app` works on pytest 9.2.

- **Nine more modules pass the type checker** (TO DO FL-112, 29 October
  2026): `account_kit`, `countries`, `csrf`, `participant`, `routing`,
  `security_headers`, `translations`, `twofactor` and `withdrawal_kit` join
  `TYPED` in `tests/test_typed_interfaces.py`, which now checks 25 modules.
  Annotations only, plus a few narrowing lines (`assert`, `cast`) where the
  code already guarantees the value, each with its reason beside it. The
  kits' routes are annotated `-> Response`, which FastAPI reads as "no
  response model", as before: the routes, their parameters and the OpenAPI
  schema are identical before and after (compared). New shared types:
  `twofactor.BcryptModule` (what the helpers use of `bcrypt`, now the type
  of `AccountKit.bcrypt`) and `participant.Execute` / `QueryOne` (the DB
  callables' documented contract), all for the checker only.
  `twofactor.is_required` and `account.validate_email(current=)` now say
  they accept None, which they always handled. One defect the checker
  found is fixed: `withdrawal_kit`'s two POST routes read `request.form()`
  and called `.strip()` on whatever came back, so a hand-made multipart
  request with a file under `token`, `confirm`, `code` or `email` answered
  500. They now keep text fields only, and a file counts as an empty
  field. Test:
  `tests/test_withdrawal_kit.py::test_a_file_sent_in_place_of_a_text_field_is_no_value`
  (red without the fix).

- **`registry.py`: OrgDesignSim's card describes the game a session starts in**
  (OD-003, owner, 28 October 2026). It said "~60 min" and "Across 52
  simulated weeks they restructure it, week by week", the Legacy sandbox;
  since OD-008 a new session starts in the 12-month studio. Now: "10–30 min
  + debrief" (OrgDesignSim's welcome page states 10 to 30 minutes), six or
  twelve simulated months played round by round, and "creates a session".
  Seen on the hub's /about and /llms.txt once the hub runs the release.
  Test: `tests/test_orgsim_card.py` (all three fail on 1.97.0).
- **`testing/split_app.py`: the view works on pytest 9.2** (TO DO FL-114,
  28 October 2026). pytest 9.2 takes the value a monkeypatch undo puts back
  from the target's `__dict__`, where 9.1 used `getattr`; the view's own
  `__dict__` held none of the tool's names, so on 9.2 every undo deleted the
  patched name from every module. `view.__dict__` now returns the tool's
  names (read-only), so the undo restores them on either version. Tests only;
  nothing a tool runs in production changes. Test:
  `tests/test_split_app.py::test_the_view_holds_its_names_where_pytest_9_2_reads_the_old_value`
  (red on 1.97.0 under any pytest), and the existing
  `test_a_patch_reaches_every_module_that_holds_the_name` now passes on 9.2.0.
  The fleet stays on `pytest==9.1.1`; moving it is safe once a release with
  this fix is active.


## 1.97.0 — 2026-10-27

A passkey sign-in asks the browser at once (owner, 27 October 2026: in
Safari the fingerprint prompt took a long time to appear), and the first
sixteen modules are type-checked.

- **`passkeys.js`: the button uses a challenge the page already holds.** A
  click used to ask the server for a challenge and only then ask the browser,
  a round trip after the click; Safari ties a passkey request to the click
  that starts it. Every challenge request replaces the one in the server's
  cookie, so the page now keeps the options of the latest one (the autofill
  request's, or in the passkey-first view one fetched from
  `data-autofill-url` for the button, renewed on the same four-minute clock)
  and asks the browser inside the click. A ready challenge is used once and
  only while it has more than a minute left; without one the click fetches a
  challenge first, as before, and never while another is on its way. A
  browser without the autofill offer keeps a challenge ready too. No server
  change: same routes, cookie, budgets and one-use rule.
- Tests: `tests/test_passkeys_browser.py` drives the master in Chromium and
  WebKit under a strict CSP with a stand-in for the browser's dialog (the
  normal page, the passkey-first page, no ready challenge, a cancelled
  prompt); against the 1.96.0 script it fails on "the browser was asked after
  the click".
- **Type checking starts** (the third review of 27 October 2026): sixteen
  interface modules pass mypy's strict flags (`[tool.mypy]` in
  `pyproject.toml`, `tests/test_typed_interfaces.py`, mypy pinned in
  `requirements-test.txt`). Annotations only, plus a cast on `once()`'s row
  count and on the rate limiter's 429 page, and lockout's "no lock" test
  written as `is not None`. The other nine modules follow (TO DO FL-112).
- `.gitignore` ignores `*.egg-info/`.
- `requirements-test.txt` pins `pytest==9.1.1`, as the nine tools do. It was
  unpinned, so the release matrix's fresh environment took pytest 9.2.0, under
  which `tests/test_split_app.py` fails (TO DO FL-114).


## 1.96.0 — 2026-10-27

The account gate denies by default (an external review of 27 October 2026,
after OWASP's "deny by default").

- **A failed account lookup refuses the request.** `account_gate` answered a
  lookup that raised by letting the request through, on the reasoning that
  every page checks the session again. A page checks who is signed in, not the
  temporary password or the missing authenticator the gate enforces, so a
  lookup that failed in the gate and succeeded on the page let either pass for
  that request. Now: 503 with a short "Temporarily unavailable" page
  (`GATE_UNAVAILABLE_HTML`, `Retry-After: 30`, `no-store`), and the traceback
  in the tool's logger (`kit.logger`).
- **Paths open under both restrictions are not looked up:** sign-in, sign-out
  and the reset and verify links answer the same whoever is signed in, so the
  login page still shows its form while the database is down.
- **The lookup runs in a worker thread** (`run_in_threadpool`): it is a
  blocking database call, and the gate runs on the event loop of every
  backoffice request.
- Tests: the gate refuses and logs; the review's sequence (the first lookup
  fails, the second would succeed) never reaches the page; the login page needs
  no lookup; the lookup is off the main thread. Whiteout's and Moral Mirror's
  suites were changed first where they leaned on the old fail-open.


## 1.95.0 — 2026-10-27

The privacy pages say how long backups really last (TO DO FL-110, owner's
wording of 27 October 2026). One template, `legal_templates/_processors.html`,
in English and German; it is rendered by every tool's privacy page.

- **The OneDrive copies are daily** (the page said weekly; daily since
  26 October 2026).
- **The erasure paragraph names what can keep an off-site copy longer:** "up
  to 14 days" on the server and "normally up to 30 days" off-site, then the
  two cases. If new backups stop reaching the off-site copy, the existing ones
  stay until new ones replace them; and Microsoft keeps a deleted file in its
  recycle bin for up to 93 days and in its own backups for up to 14 days more
  (a work or school OneDrive, per Microsoft's support pages), encrypted
  throughout.
- The two numbers now hold: server-ops' deletion jobs delete one day earlier
  (the server job kept copies 15 to 16 days, the Mac's pull 31), and
  `server-ops/tests/test_backup_retention_matches_the_privacy_page.py` ties
  the published numbers to both jobs.
- **`testing.split_app` lets a module's own dunders through its guard.** The
  test view refuses a read of a tool's names from the tool's runtime code; on
  Python 3.14, which the release check now uses for this package as for the
  tools, `import app` inside a function reads `app.__spec__` first, so the
  refusal named `__spec__` instead of the name it exists for. Dunders pass;
  every name the tool defines is still refused. Tests only (the view exists
  in tests); `tests/test_split_app.py` has the case.
- A template change, so a code release: `verify`, then `refresh` restarts
  the nine services onto it.


## 1.94.0 — 2026-10-27

One chart routine instead of two (TO DO FL-098 point 1); a front-end master
only, so the release is assets-only.

- **`pdf-report.js`: `PhrononPdf.svgCanvas` draws through the chart engine.**
  It used to rasterise a chart with its own code; it now returns the canvas of
  `PhrononCharts.chartPng` (svg-charts.js), so a chart in Layoff's results
  report and in Whiteout's session report and ZIP prints as the engine saves
  it: from its viewBox, on white, in the font the page showed. Same contract,
  `{canvas, width, height}`, and the same pictures: ten chart types drawn by
  the engine came out identical, pixel for pixel, through the old routine and
  the new one in Chromium and WebKit. Only an SVG whose text has no font of
  its own would change (an image of an SVG knows no page font, so the old
  routine printed it in the browser's serif); none of the three reports has one.
  A page that prints charts must load svg-charts.js (all three already do);
  without it a chart is skipped and the report still comes out. Test:
  `tests/test_pdf_report_browser.py`, the picture compared with the engine's
  pixel for pixel in Chromium and WebKit, and a page without the engine.
- The same test finds whichever jsPDF the tools carry (`jspdf-*.umd.min.js`
  in their `static/vendor/`), so it keeps running when they move past 2.5.1.


## 1.93.0 — 2026-10-26

One optional argument; nothing a tool calls today changes (TO DO FL-090 (b)).

- **`csrf`: `session_id_of=`** on `CSRFMiddleware` and `get_csrf_token`, a
  `callable(request) -> str | None` naming what a token is bound to. For a
  tool whose session cookie rolls on every response, so binding to the raw
  cookie (`session_cookie=`) could never match: it returns the cookie's stable
  part, the account and its session epoch, or `None` for a visitor. When
  given it is used instead of `session_cookie`; without it nothing changes.
  Controversy Generator, unbound until now, is the first user. Tests:
  `tests/test_csrf.py`, the four `session_id_of` tests.


## 1.92.0 — 2026-10-26

Two new modules and a chart export (TO DO FL-098 points 6 to 8); nothing a
tool calls today changes.

- **`scheduler`: one background clock for the eight tools that run one.**
  `Scheduler(name, skip_env=, skip_under_pytest=, logger=)`, `add(job, every=,
  first_after=, heartbeat=)`, `start()`. It refuses to start under the
  deploy's boot check, a tool's skip switch or (when asked) pytest, and says
  so in words the deploy's tripwire does not match; its start line contains
  "clock started", which the tripwire does. A job that raises is logged with
  its traceback and runs again on schedule; `heartbeat=` stamps
  `retention_heartbeat` only after a run that returned (FL-050). `logger=`
  takes the tool's own logger: under uvicorn this module's logger has no
  handler, so the start line would miss the journal and the boot-check
  tripwire would read a log without it. Tests: `tests/test_scheduler.py`.
- **`translations`: one `i18n/<lang>.json` loader and `t()`** for Layoff,
  Whiteout and Polarity Profiler, with PP's behaviour as the floor: each file
  parsed once, a language merged over English per string, list indexes in
  keys, `html=True` for the template translator (values escaped, the
  translation's own markup kept), and a placeholder typo logged with a
  fallback to English instead of an exception. `Catalog.load()` hands out a
  copy parsed from cached JSON; `Catalog.as_json()` is that JSON for a page
  that gives its strings to the browser. Needs `markupsafe` for `html=True`,
  now named in the `web` extra. Tests: `tests/test_translations.py`.
- **`svg-charts.js`: the fleet's chart export.** `chartPng`,
  `exportChartPng`, `tableCsv`, `zipBlob`, `exportChartsZip`, `saveBlob`,
  `exportName` and `blobDataUrl`, replacing the copies in Drawbridge,
  Inequality, Layoff and Whiteout and the two JSZip archives. A changed
  master: every tool that carries `svg-charts.js` gets the new copy with
  this release. Test: `tests/test_chart_export_browser.py` (Chromium and
  WebKit, Whiteout's CSP).

## 1.91.0 — 2026-10-26

One new shared master; nothing a tool calls changes.

- **`pdf-report.js`: one PDF builder for the three reports made in the
  browser** (TO DO FL-098; owner, 26 October 2026). Layoff's results report,
  Polarity Profiler's profile and Whiteout's session report each had their own
  page cursor, page-fit check, SVG rasteriser and character rules (Layoff had
  none). `PhrononPdf.report()` holds that machinery; each report keeps its own
  cover and design. `safe()` takes Whiteout's rules, the strictest, and keeps
  the dashes, curly quotes, bullet and ellipsis WinAnsi has: they print and
  measure correctly in jsPDF's built-in fonts (checked in Chromium and WebKit),
  so Whiteout's report shows them again instead of ASCII stand-ins, and
  Polarity Profiler's em dashes stay em dashes. A tool adopts it by listing
  `pdf-report.js` in `ops/tool.json` after this release is active.
  Test: `tests/test_pdf_report_browser.py` (Chromium and WebKit, Whiteout's CSP).

## 1.90.0 — 2026-10-26

TO DO FL-109, the last line of FL-097 and FL-098 point 3. Nothing a tool calls is added.

- **`participant.issue_resume_token` is gone.** It stored a resume link
  before the caller sent it, so a failed send left the participant without a
  working link. 1.89.0 added `send_resume_link`, which stores only after the
  send, and kept the old function because the tools' live commits still
  called it. Since 26 October 2026 every tool that mails a resume link runs
  `send_resume_link`, and the deploy gate's participant check asks for it.
  `test_resume_link_is_one_live_link_one_use_and_throttled` now goes through
  `send_resume_link`; `test_the_store_first_function_is_gone` keeps it gone.
- **`lockout` no longer calls `datetime.utcnow()`**, which warns from Python
  3.12 on (TO DO FL-097, the fleet's move off 3.10). `_utcnow()` gives the
  same naive UTC value, because the `locked_until` columns hold naive UTC.
  Test: `tests/test_lockout_clock.py` (fails with utcnow back).
- **Two shared masters: `flow-preview.js` and `flow-preview-frame.js`**, the
  educator's preview of the participant screens (FL-041) in Drawbridge,
  Inequality, Moral Mirror and Whiteout. They were per-tool copies outside the
  drift check (TO DO FL-098 point 3): the first identical in all four, the
  second in two versions that differed only in comments. A tool's copy is
  compared once its `ops/tool.json` names it; the four do so in their own
  commits after this release is active. `shared_assets.py` also names the
  three scripts that share a name across two tools but not their code.

## 1.89.0 — 2026-10-26

TO DO FL-104: mail that can fail without saying so. Every change keeps the
live tools working as they are (each answer is new, each parameter optional);
the tools adopt them in their own commits.

- **`emails`: five more senders say whether the mail left.**
  `send_email_change_confirm`, `send_email_change_notice`,
  `send_two_factor_reset_notice`, `send_two_factor_confirmation` and
  `send_participant_resume` answer True once the mail server took the mail and
  False when SMTP is not configured (the two-factor confirmation also after a
  failed send, which it logs and never raises). They answered None either way,
  so their test-mail samples counted as delivered on a machine without SMTP.
  Tests: `tests/test_every_sender_says_whether_it_sent.py`.
- **`participant.send_resume_link`: a resume link is stored only once its
  mail went out.** The rule `withdrawal_kit.send_fresh_links` follows for
  deletion links. `issue_resume_token` stored the link first, so a failed
  send retired the participant's earlier link and left them none that worked.
  It answers None when throttled, True when mailed and stored, False
  otherwise, and logs each failure with the caller's `where` (recipient
  domain, never the address). `issue_resume_token` stays until every tool's
  live commit uses the new function. Tests in `tests/test_participant.py`.
- **`rate_limit.RateLimitMiddleware(limited_response=...)`.** A refused
  request gets the tool's own page, status 429 and Retry-After, instead of a
  line of JSON. Without it, or when the page fails (logged), the JSON answer
  goes out as before. Tests in `tests/test_rate_limit.py`.
- **`mail_diagnostics.raise_if_not_sent`**, the one copy of the check seven
  tools each had in their test-mail script: False fails the sample, True and
  None count as sent.
- **Test kit:** `testing.email_delivery.run_sample` and `answering_samples`
  (a sample fails only when its sender says nothing was sent, checked through
  the tool's own wrapper) and `testing.rate_limit_page` (a refused request
  gets the tool's page).

## 1.88.0 — 2026-10-25

One published sentence pair, no code change.

- **`legal`: healthchecks.io is named for the alert check too (TO DO
  FL-107).** The fleet's alert job (`server-ops/alert_check.py`) now pings a
  healthchecks.io check on every run, so the owner hears when the job or the
  server goes silent. `legal_templates/_processors.html` said healthchecks.io
  receives backup-run pings only; the list entry and the transfers paragraph
  now name the backup run and the alert check, in English and German, in the
  wording the owner approved on 25 October 2026. Each line still ends in "no
  participant data and no content", where `legal_check.py` and
  `test_shared_blocks_render_identically` anchor. New test:
  `test_healthchecks_is_named_for_the_alert_check_too`. The tools'
  `notice_version` and `last_updated` stay: what participants are told about
  their own data is unchanged.

## 1.87.0 — 2026-10-25

The first release after the FL-076 freeze (4 to 18 October 2026): five
items that waited for it. Every change keeps the live tools working as they
are; FL-079 removes only what no tool has used since 4 October.

- **`legal`: the frozen legal table is gone (FL-079).** `legal_conf.TOOLS`,
  `get_tool()`, `legal_content.export_legacy_entry()` and the call of
  `build_legal_router` / `render_legal` without `config=` served only tool
  versions older than 4 October 2026 that a rollback might restore.
  `config` is now required (keyword-only in `render_legal`); a call without
  it fails at startup instead of publishing an old notice. `legal_conf.py`
  keeps `lifetime_seconds()`. The package's own legal tests render three
  example files (`tests/fixtures/legal/`); each tool keeps testing its own
  notice with `testing.legal_content`. `examples/minimal_tool` loads its own
  `legal_content/notice.json`.
- **`legal`: the legal pages' rules are one stylesheet (FL-093).** The
  35-line `<style>` block in `legal_templates/layout.html` is now
  `legal_templates/legal.css`, unchanged, served by the legal router at
  `/legal.css` and linked as `/legal.css?v=<hash of the file>` (cached a year).
  `add_legal_stylesheet(router)` and `STYLESHEET_URL` serve and link it from a
  tool's own legal router; `render_legal` without `stylesheet_url` carries
  the same file inline, so Moral Mirror's two doors keep their layout until
  they serve it. Old and new pages compared in headless Chrome, 1200 and
  390 px, light and dark: pixel-identical. The unused `navbar.html` and
  `footer.html` (each with a `<style>` block, used by no tool) are deleted.
  Ships `legal_templates/*.css` as package data; imports MarkupSafe (Jinja2's
  own requirement).
- **`account_kit`: `cookie_setters_take_request` (FL-090 (c)).** True: the kit
  passes the request as the last argument of `secure_cookies` and the three
  cookie setters, for a tool that decides the Secure flag per request
  (Controversy Generator's middleware and Polarity Profiler's ContextVar did
  it by hand). False, the default: every adapter unchanged.
- **`testing.schema_check`: the schema check every tool copied (FL-088).**
  `SchemaSqlMatchesTheMigrations` (a tool sets `ROOT` and
  `NOT_FROM_A_MIGRATION`), and `schema_names()`, `migrations_text()`,
  `named_in()` for a tool's own extra checks. Same rules and messages as the
  nine copies; on the nine tools' real files it gives each copy's verdicts.
  The copies stay until each tool switches to the wrapper.
- **`country-other.js` (FL-102), a changed master.** Finds a box joined to the
  form with a `form=` attribute (it looked only inside the form element), and
  its comment says what really happens without the script (the box stays
  hidden). Tested in Chromium and WebKit. The six tools' copies were synced
  before this release's matrix and go live with each tool's own deploy;
  `verify` leaves the copy test out, as for every master change. No change to
  `shared_assets.py`.

## 1.86.0 — 2026-10-14

- **`countries`: one country list for the fleet (FL-098 point 5).** The 193 UN
  member states with ISO alpha-2, alpha-3 and numeric codes, English and
  German names, the 7-region roll-up and the UN M49 sub-region, plus "Other /
  not listed". `options()` builds a select storing alpha-2, alpha-3 or the
  English name; `lookup()` reads every spelling a tool has stored (including
  non-member entries kept for old answers); `region_of()` and
  `subregion_of()` group answers; `stored_names(region)` lists every stored
  spelling in a region, for PP's SQL filter. No pycountry: the data is in the module.
  Library only; no tool uses it yet.
- **`demographics`: one scheme for the questions about you (owner, 14 October
  2026).** Age in six bands (under 25, 25–34, 35–44, 45–54, 55–64, 65 or
  older), gender in five options (woman, man, non-binary, another gender
  identity, prefer not to say), English and German labels, the stored value
  English in every language. `clean_age`, `clean_gender` and `clean_country`
  read a submitted form; `canonical_age` and `canonical_gender` read what a
  tool stored before (every spelling live on 14 October converts, except a
  band of another scheme such as "20–29", which stays as stored);
  `age_label` and `gender_label` show either. `clean_country` stores a
  member state as the select offers it, the typed text behind "Other / not
  listed", or "Other / not listed" when the box is left empty.
- **`country-other.js`, a new shared master.** Shows the typed box behind
  "Other / not listed" only while that choice is selected and empties it
  when it hides. Replaces five tools' own copies as each adopts the scheme;
  no tool carries it yet.

## 1.85.0 — 2026-10-12

- **`emails.send_password_reset` returns whether it sent (FL-096 (d)).** True
  once the mail went to the server, False when SMTP is not configured (nothing
  sent; the link logged or withheld as before). It returned None either way,
  so an admin's "send reset link" reported success on a box without
  SMTP_PASSWORD. A failed send still raises. Backward compatible: a caller that
  ignores the value behaves as before; the eight tools' admin routes treat
  `False` as "could not be sent".

## 1.84.0 — 2026-10-11

Front-end assets only; no Python changes. The owner's password manager
(LastPass) filled both fields of the sign-in page, so the browser offered no
passkey and the password was never empty: neither way in of 1.83 started.
Owner's decision: the page remembers, per browser, that a passkey was used.

- **`passkeys.js`: the passkey first, once this browser has used one.** After
  a passkey sign-in the browser keeps `phronon-passkey-signin` = `1` in its
  own storage (localStorage; never sent to the server). On the next visit the
  sign-in page hides the form and the `data-passkey-or` line and shows the
  `data-passkey-use-password` element, whose link brings the form back for
  that visit. Private browsing or blocked storage: no marker, the page stays
  as it was. Each tool's cookie table lists the marker (wording approved by
  the owner).

## 1.83.1 — 2026-10-11

1.83.0 with the autofill route at `/backoffice/login/passkey/autofill`
(`AUTOFILL_OPTIONS_URL`). Moral Mirror's live pilot answers
`/backoffice/login/passkey/autofill-options` itself, and its live commit has
a test that refuses a path answered twice, so `verify` could not pass 1.83.0
against it, and its new commit (without the pilot) cannot be deployed before
the release is active. A path of the kit's own removes the deadlock. Every
tool's template and the hub (`/admin/login/passkey/autofill`) use the new
path.

- **1.83.0 was tagged and published, never activated.**

## 1.83.0 — 2026-10-11

Signing in with a passkey without typing (owner, 10 October 2026: "after
setting up a passkey, other sites know that this is established"). Piloted on
Moral Mirror on 10 October; Python and one shared JS master change, the asset
map does not.

- **`passkeys.js`, the sign-in page:** as the page opens it asks the browser
  for a passkey with mediation "conditional", so a browser that holds one
  lists it in the e-mail field's autofill (the field needs
  `autocomplete="username webauthn"`, the login block `data-autofill-url`).
  The waiting request is renewed every four minutes, before its five-minute
  challenge expires, and cancelled before the button asks. "Log in" with the
  password left empty asks for the passkey in place of sending the form. A
  passkey picked and refused is offered again twice at most.
- **`account_kit`: `POST /backoffice/login/passkey/autofill-options`**
  (`AUTOFILL_OPTIONS_URL`, in `PATHS`): the sign-in challenge on a budget of
  its own, `AUTOFILL_LIMIT` = 20 a minute per address. On the shared
  `SIGN_IN_LIMIT` every page view would have cost the password form a try.
- **`account_kit` sign-in: an empty e-mail or password gets the page back**
  with `SIGN_IN_INCOMPLETE` (400), looks nothing up and counts against
  nobody. Both fields were required by the route itself, so an e-mail alone
  answered FastAPI's raw 422 JSON (the owner met it on 10 October).
- Each tool's `passkey_challenge` cookie row says the cookie is also set
  while the sign-in page is open in a browser that can offer a passkey (the
  tools' own notices; wording approved by the owner on 10 October).

## 1.82.1 — 2026-10-09

Front-end assets only; no Python changes. Polarity Profiler's radars leave
Chart.js for the fleet's chart engine (TO DO FL-027), so the last Chart.js in
the fleet goes.

- **`svg-charts.js` `drawRadar` gains options**, all optional, so every chart
  already drawn by it renders exactly as before: per series `dash` (a dashed
  outline, for a reference such as a session average), `fill: false`,
  `points: false` and `pointColors` (a colour per spoke for the dots); per
  chart `spokeColors` (a colour per spoke label), `legend: false` (one legend
  for several radars, kept by the page), `ringLabels: false`, `labelSize` and
  `labelRoom` (whole-word spoke labels, which the 26-unit default clipped). A
  radar without a legend no longer reserves the legend's height.
- **`chart-table.js` has no user left** (Polarity Profiler showed its radars'
  figures beside them or in an aria-label instead). Its master and its entry
  in `shared_assets.py` go with the next release that changes Python anyway:
  touching the asset map makes a release "code", and a code release is
  verified against every tool's live commit, whose copies of the old master
  cannot pass the drift check against a new one.
- **1.82.0 was tagged and never published.** It retired `chart-table.js`
  together with the engine change, which made it a code release that the
  live commits could not verify (they still carried the old engine copy).
  1.82.1 carries 1.82.0's `svg-charts.js` byte for byte.

## 1.81.0 — 2026-10-08

A defect fix allowed under the FL-076 stabilisation: e-mail addresses reached
the journal through SMTP errors (TO DO FL-096, best-practices review).

- **`log_privacy.install_address_redaction()`** wraps logging's record factory
  so every record in the process, from every logger including uvicorn's, comes
  out with `***@domain` in place of an address: the message, each argument (an
  exception passed as `%s` too), and the traceback, which is formatted once,
  redacted and cached in `exc_text`. Argument tuples keep their shape, so
  uvicorn's access formatter still works. Idempotent. When the mail server
  refuses a recipient, `SMTPRecipientsRefused` carries the full address, and
  every handler that logged it wrote the address to the journal.
  `tests/test_log_privacy.py`.
- **Kit check `testing.log_privacy.assert_addresses_never_reach_the_log()`**,
  for each tool's `tests/test_fleet_baseline.py`: fails unless the tool's
  process installed the redaction, and proves it on a refused-recipient
  traceback.
- **The shared SMTP conversation times out after 30 s** (`emails.SMTP_TIMEOUT_SECONDS`).
  It had no timeout, so a mail server that stopped answering held the request
  forever; some tools now send the reset mail before answering the admin.
- **Lint clean under `server-ops/ruff.toml`**: three unused imports gone; the
  CSRF body parse catches `ValueError` and the passkey challenge reader
  `(KeyError, TypeError, ValueError)` where both caught everything; the two
  silent `conn.close()` catches in `audit` say why.

## 1.80.0 — 2026-10-07

Two defects the 1.79.0 rollout left (TO DO FL-090 (a), FL-091).

- **A link to the sign-out address offers the button.** Since 1.75.0 sign-out
  is a POST with the session's token, so an old tab, a bookmark or a GET "Log
  out" link from before got a bare 405 and stayed signed in. `GET
  /backoffice/logout` now shows the kit's page `sign_out.html` with the button
  (a signed-out visitor gets the tool's signed-out answer); the GET itself still
  signs nobody out. `GET_PATHS` includes it, so `testing.account_kit`'s
  mounted-once check expects it.
  `test_a_link_to_sign_out_offers_the_button_and_signs_nobody_out`.
- **The withdrawal-link mail promises a research record only where there is
  one.** `emails.withdrawal_link_bodies` and `send_withdrawal_link` take
  `research=True` (the old text, the default); a tool that keeps no research
  record past its deadline passes False and the mail drops the sentence about
  one. `tests/test_withdrawal_link_mail.py`.


## 1.79.0 — 2026-10-07

The owner's harmonisation of 6 October 2026 (README §11, "One fleet behaviour
for a participant's deletion…"): three new kits and the account kit's last
adapter fields. FL-076's owner-instructed exception.

- **`withdrawal_kit` (new).** A participant's deletion on request, one
  behaviour for every tool: `WithdrawalKit` holds the tool's data (lookup,
  kind, delete, forget_browser, describe; the recovery four link_rows,
  store_token, link_url, send_link, all or none; render, confirm_word, prefix,
  csrf_ok, client_ip, logger) and `build_withdrawal_router(kit)` serves
  GET/POST `/withdraw` and, with recovery, GET/POST `/withdrawal-link`. The
  typed word is checked first and every locale's word counts
  (`participant.WITHDRAW_CONFIRM_WORDS` gains WITHDRAWAL, WIDERRUF and the
  other locales' words); 10 tries in 5 minutes per client, GETs with a token
  included, answered with the tool's page and 429; the link form answers the
  same page whatever the address and mails afterwards (`send_fresh_links`),
  storing the new hash only once `send_link` returned True; one log line with
  the kind. `token_from` reads the token out of a pasted link.
  `tests/test_withdrawal_kit.py` (10).
- **`join_sheet` (new).** `JoinSheet(find, join_url, context, render)` and
  `render_join_sheet(request, code, sheet, lang)`: the code upper-cased
  (`session_code`), 404 for a code with no sheet, `X-Robots-Tag: noindex`, 20
  requests a minute per client, and `qr_svg(url)`, the QR inline at error
  level M. `tests/test_join_sheet.py` (5).
- **`routing`: language twins.** `lang_prefix`, `locale_prefixes`,
  `add_language_twins(router, locales, paths, keep_prefix=…)` (`/en/x` 301 to
  `/x` for GET and HEAD unless kept; an unknown language 404) and
  `guard_query_lang(router, locales)` (a `?lang=` the tool does not serve is
  404). On FastAPI 0.139 an included router's route builds its handler from
  `get_route_handler()` on every request, so the guard wraps that. A twin does
  not match a first segment that is no language of the tool, so routing goes on
  to later routes (`/{lang}/report/{token}` had shadowed a later router's
  `/withdraw/report/{x}`).
  `tests/test_routing_language_twins.py` (11).
- **`account_kit`: the remaining adopters' data (FL-083).** AccountTables
  `password_column` and `name_column`; AccountKit `verify_password` (Layoff's
  legacy hashes), `strip_passwords` (Controversy Generator) and
  `gated_prefixes` (Layoff's `/admin`). The admin check ignores the role's case
  (FL-083 (f)). Every self-service reset request is audited, mail sent or not
  ((d)), and every account mail goes after the response ((e)). A reset link
  stored as the full SHA-256 (two adopters' old shape) still works. An address
  change confirms with one conditional UPDATE, so a second click finds the link
  used. A bcrypt check that raises on a foreign hash counts as no match.
  `tests/test_account_kit.py`: 7 new tests.
- **A stripped password meets the policy without its blanks.** With
  `strip_passwords`, the policy judged the typed value and the stripped one was
  stored, so ten characters and two blanks passed the twelve-character rule
  (found by Controversy Generator's adoption). Reset and password change now
  judge, and compare, the stripped value.
  `test_a_stripped_password_meets_the_policy_without_its_blanks`.
- **The forced authenticator setup page can sign out.** The gate holds an
  administrator without an authenticator on `/backoffice/two-factor`, which
  passes no `account`, so the tool's nav offered no sign-out, and sign-out is a
  POST since 1.75.0: the page was a dead end. It now carries the sign-out form
  with the session's token. `test_an_administrator_held_at_enrolment_can_sign_out`.
- **`emails.send_withdrawal_link` returns whether the mail went out** (False
  without a mail server), which the withdrawal kit needs to keep an old link
  alive. `tests/test_withdrawal_link_mail.py` (2).
- `testing.manage_account` knows the kit's `password_ok`.


## 1.78.1 — 2026-10-06

A defect fix that every tool runs, and the FL-061 test kit.

- **`request_ip.client_ip` believes only the address nginx appended.** nginx
  sends `$proxy_add_x_forwarded_for`: the client's own X-Forwarded-For, then
  the address nginx saw. The function took the FIRST entry, so any client
  chose its own rate-limit bucket and its audit address by sending the header.
  It now walks the header from the right past trusted proxies. Every app-level
  rate limit (sign-in, withdrawal, link mails) and every audit row's address
  are keyed correctly again; nginx's own per-address limits held throughout.
  `tests/test_rate_limit.py`: a spoofed first entry is ignored, a chain of our
  own proxies ends at the outermost one's address.

Test kit (FL-061); nothing a running service imports:

- **`testing.fleet_baseline` is strict wherever there is a database (FL-061).**
  `strict_here` is true on the server, in CI (`GITHUB_ACTIONS`) and when
  `DB_NAME` ends in `_test` (server-ops/run_tests.py with `.env.test`); a bare
  local `pytest` stays lenient. The anonymous-access and entry-address checks
  ask every route before their verdict, so a 5xx on one page can no longer
  hide a later page that lets an anonymous visitor in.
- **`testing.run_reporting.NEVER_ALLOWED_SKIPS` (FL-061).** A skip saying the
  app, FastAPI or the test client could not be imported counts as unexpected
  whatever a tool's allow-list says, so where a run is a gate it fails.
- `tests/test_fleet_baseline_kit.py`: 15 tests; 11 fail against 1.78.0.


## 1.78.0 — 2026-10-06

The contract steps of FL-080 and FL-083: every tool's LIVE commit now uses the
new shapes, so the old ones go. FL-083 expanded in 1.75.0; FL-080 in each
tool's own tests, live in all nine since 6 October. With them, the complete
audit vocabulary.

- **`shared_assets`:** `ONLY_FOR`, `TOOLS`, `assets_for(tool)` and
  `drifted(tool, dir)` are removed. Which masters a tool carries is its own
  `ops/tool.json` (operations.shared_assets), read by
  `server-ops/sync_shared_assets.py` and each tool's
  `tests/test_shared_assets_match.py`; the module keeps `ASSETS`,
  `master_path()` and, as prose, why a tool carries fewer (FL-080).
- **`account_kit`:** `account_kit_v1.py` (the frozen 1.74.0 kit that served an
  adapter in phase 1's shape) is deleted, with the phase-1 fields
  `register_failure`, `error_status`, `login_rate_limit` and
  `AccountTables.last_login_at`. `AccountTables.transaction`,
  `set_pending_cookie`, `not_an_admin` and `after_two_factor_reset` are
  required again. The switches `password_change_checks_confirmation` and
  `sign_in_page_shows_messages` are removed and their behaviour is the only
  one: a password change checks the confirmation and refuses the current
  password, and the sign-in page shows the keyed `?msg=`/`?err=` texts. Moral
  Mirror and Drawbridge set neither (FL-083 (c), (g)).
- **`testing.account_kit`:** `kit_routes()` is the whole kit's route set;
  `sign_in=True` is still accepted, `sign_in=False` raises. `PHASE_1_MODULE`
  is gone. `testing.manage_account` drops `KIT_V1_PY`.
- **`testing.split_app`:** `mock.patch.object(view, name, ...)` restores
  every module on exit. It deletes the name and sets it again, because the
  view finds names through `__getattr__`; the delete took the name out of
  every module and the set then raised. The view now puts a name it deleted
  back where it was (FL-089).
- **`audit.ACTIONS` is complete** (TO DO FL-089): every action name a tool or
  the account kit writes, 79 in all, grouped by topic. It held 18 while the
  fleet wrote about 60. New: `audit.SYNONYMS`, the names one tool wrote for an
  event the vocabulary names otherwise (`class_anonymized`, `session_deleted`,
  OrgDesignSim's `scenario_*`, ...) with the name to use; both stay listed,
  because stored rows keep the name they were written with. Nothing at runtime
  reads either; server-ops/audit_wiring_scan.py (deploy step 1b) refuses a tool
  that writes an unlisted name, or a synonym it did not already write.

## 1.77.0 — 2026-10-05

- **`testing.split_app`:** a tool's tests after its `app.py` is split into the
  standard layout (FL-089). `view(app, root)` is one namespace over the split
  modules: reading a name finds the module that defines it, and a patch
  (`monkeypatch.setattr(app, "send", fake)`) reaches every module bound to the
  same object, so a test can never silently stop faking because the caller now
  looks the name up elsewhere. `install()` puts the view in place of `app` for
  suites that `import app` at the top; `install_on_import()` does it on the
  first import, for a conftest that must not import the app. The view refuses
  reads from the tool's own runtime code: Whiteout's retention.py reached
  `app._exercise` through a lazy `import app`, which the split would have
  broken in production while every test passed. `runtime_source(root)` /
  `runtime_files(root)` are every runtime module, app.py first, for source
  checks.
- **`testing.head_safety`:** a GET branch that always returns ends what a GET
  can reach (Layoff's round-2 door renders on GET; only its POST admits), and
  a function defined inside a handler is reached through its calls, not
  walked (Controversy Generator's reset handler defines `_mark_used` and calls
  it on POST only). `problems(..., cookie_gated={path: reason})` lets a GET
  that writes keep HEAD when the write needs a sign-in or a participant's
  cookie, which a scanner never sends, and the link is one scanners see (the
  fleet's dashboard address, OrgDesignSim's identity page); a declared path
  that stops writing, or is no GET route, is a problem, and a reason is
  required.
- **`testing.csrf_fetch.app_source` and `testing.manage_account`** read every
  runtime module (app.py first) where they read app.py alone: after a split
  the CSRF check and the account handlers live in core.py and
  routes_accounts.py.

## 1.76.0 — 2026-10-05

- **`routing.answer_head(router_or_app, unsafe_paths=...)`:** one rule for HEAD
  in every tool. Read-only GET routes answer HEAD, so corporate link scanners
  (SafeLinks, Zscaler, FortiGate) do not see 405; the GETs that write are named
  and keep GET only, because a HEAD probe runs the handler and would perform
  the write (Whiteout's resume-link bug). Eight tools carried their own loop,
  and a loop over `app.routes` stops reaching routes once they move into an
  included router: apply this to each router before `include_router`. Prepares
  the fleet-wide `app.py` split (FL-082).
- **`testing.head_safety`:** Whiteout's guard for the whole fleet.
  `problems(app, tool_root)` reads the routes from the RUNNING app (included
  routers too) and a call graph over the tool's runtime modules and this
  package: a GET that writes and answers HEAD, or a read-only GET that does
  not, is a problem. A write is a write helper called by name, with literal
  SQL decided by its first word, hidden SQL counted as a write unless the
  function fetches rows, the tool's `db.py` judged at the call site, and only
  the branches a GET request can take. Calibrated on the fleet: Whiteout's
  hand-kept list reproduced exactly; Polarity Profiler, Inequality and the hub
  clean; 13 writing GETs in five tools to be named or fixed as each adopts it.

## 1.75.0 — 2026-10-05

- **Runs the code that is live (expand, then contract).** An adapter in phase
  1's shape (it passes `register_failure`: Moral Mirror's and Drawbridge's
  code before their phase-2 deploys) is served by `account_kit_v1`, a frozen
  copy of 1.74.0's kit, so moving the fleet to 1.75.0 changes nothing for
  them until they deploy phase 2. `AccountKit` is keyword-only so phase 2's
  new fields can be absent in phase 1's shape; a mixture of the two shapes is
  refused. `testing.account_kit` and `testing.manage_account` read whichever
  generation a tool mounts (`kit_routes(sign_in=True)` for phase 2). Found by
  the candidate matrix: the first 1.75.0 commit (07d98b2) made the live code
  fail at import (`last_login_at`). Delete `account_kit_v1.py` once no tool
  mounts the kit in phase 1's shape (TO DO FL-083).
- **Review fixes before release (5 October 2026), each with a test that fails
  without it:** the code prompt refuses a locked account (a right code no
  longer signs it in) and budgets guesses per account; a right password no
  longer clears the failure count while a code is owed (someone holding the
  password could re-enter it between code guesses and never reach the lock);
  failures are counted with one atomic increment (parallel failures counted
  as one); a reset link is claimed by a conditional UPDATE whose row count
  decides, and only for an active account; sign-out also clears the pending
  sign-in and the unconfirmed authenticator secret; the gate opens exact
  paths and paths below them (a bare prefix let `/backoffice/accounts...`
  through); an unknown or deactivated address costs a bcrypt check like a
  wrong password. Phase-1 adapters keep working unchanged: the new routes
  switch on only for an adapter that declares them.
- **The account kit serves the rest of the account code (TO DO FL-083).**
  New routes: `GET/POST /backoffice/login` (password, then the code prompt or
  a session), `POST /backoffice/logout`, `GET/POST /backoffice/password-reset`
  (ask for a link, set the password) and `POST
  /backoffice/users/{user_id}/reset-two-factor` (an administrator clears
  another account's second factor); every GET answers HEAD. New
  `account_gate(kit)`: the must-change and forced-enrolment middleware a tool
  installs where its own was. New `reset_token_hash(raw)`. The sign-in and
  reset pages stay the tool's own templates (`backoffice/login.html`,
  `backoffice/password_reset.html`), rendered with a fixed context.
- **The policies are the fleet's (owner's decision, 4 October 2026):
  Drawbridge's rule wherever the pilot tools differed.** (a) Every failure
  (password, code, passkey) counts by `lockout`. (b) A re-shown form answers
  400. (c) Sign-in: five a minute per address, one budget with the passkey;
  a locked account refused (429) before its password is read; "Invalid email
  or password." for an unknown, wrong or deactivated account. (d) Reset: five
  per five minutes per address; no link for a deactivated account; 400 for a
  request that is neither step; a completed reset leaves a lockout to run
  out. (e) Sign-out needs a session and its own token.
- **The forced-enrolment gate covers the account page (MM-007, DB-007).**
  Both tools' gates exempted it because it is on the must-change list, so an
  administrator without an authenticator could change their name and
  sign-in address.
- **Adapter changes (breaking for the two kit tools, which move with this
  release).** Removed: `register_failure`, `error_status`, `login_rate_limit`
  (decided points). Added: `set_pending_cookie`, `not_an_admin`,
  `after_two_factor_reset`, `reset_token_hours`; `AccountTables` gained
  `transaction` (required), `reset_tokens`, `reset_token_owner` and
  `reset_token_spent` (a flag, or a timestamp when the name ends in `_at`);
  `last_login_at` is renamed `clock` and also stamps a reset link's expiry.
  Differences kept as they were, each documented: `csrf_field_required`,
  `signed_in_redirect_status`, `drop_dead_session_cookie`,
  `sign_in_page_shows_messages`, `must_change_allows_two_factor`,
  `gate_account`. The sign-in page renders during a database outage (the
  session lookup failing counts as signed out there only).
- **`testing.account_kit`:** the route list includes the new routes;
  `assert_the_tool_keeps_its_entrance_pages` checks the two templates the kit
  renders exist, carry `csrf_token` and post to the kit's paths.
  **`testing.manage_account`** reads the kit's gate lists for a kit tool.
- Tests: `tests/test_account_kit.py` 45 → 73: the new routes driven, a
  refusing CSRF hook on every POST, each of (a) to (e), each new field, the
  gate (lists, hook, fail-open, the account page, must-change before
  enrolment). Suite: 502 passed.

## 1.74.0 — 2026-10-04

- **`frontend_assets`: every tool's own `backoffice.css` can ship without a
  full deploy (TO DO FL-078).** The pilot ran in Layoff alone, in a module of
  its own; the owner did not want one tool shipping its stylesheet
  differently from the rest. The module moved here unchanged in behaviour:
  `install(app, templates, BASE_DIR)` wraps the `asset` global (enrolled
  files come from the active immutable bundle), adds the
  one-bundle-per-request middleware and the `/frontend/<id>/<path>` route;
  `active_bundle()` feeds /health. The bundle folder is
  `/var/www/.phronon-frontend/<registry service>`. A tool without
  `frontend/contract.json` is unaffected. The web framework loads only inside
  `install`.
- **`/frontend/` is public** in `security_headers.PUBLIC_PREFIXES`, so a
  bundle keeps its year-long immutable caching instead of no-store.
- **`fleet_baseline.check_the_tools_stylesheet_ships_through_frontend_bundles`:**
  a tool with its own backoffice.css must enrol it, install the module, link
  the active bundle on the login page, serve it as immutable and name it in
  /health. Checked against a scratch bundle folder, so it runs anywhere. The
  hub has no such file and passes.

## 1.73.0 — 2026-10-04

- **A malformed passkey is refused, never a 500 (FL-086).** `passkeys.
  verify_registration` and `verify_authentication` caught py_webauthn's
  "invalid response" errors but not its parse errors (`InvalidJSONStructure`,
  `InvalidCBORData`, ...), so broken JSON or nonsense CBOR with a valid
  challenge ended in a server error, in all nine tools: when adding a passkey
  (signed in) and when signing in with one (anonymous, but only with a real
  credential id, since the tool looks the passkey up first). Both now catch
  `WebAuthnException`, the base of everything py_webauthn raises, and answer
  with the usual `PasskeyError` refusal. Test:
  `test_a_malformed_credential_is_refused_at_both_steps` (six broken variants
  of a real credential at each step; red before the fix).

## 1.72.0 — 2026-10-04

- **The account kit (TO DO FL-083, pilot).** New `account_kit.py`:
  `build_account_router(AccountKit(...))` serves the routes an account holder
  uses on themselves — the code prompt after the password (`/backoffice/verify`),
  setting up / replacing / switching off the authenticator and new recovery
  codes (`/backoffice/two-factor`), the five passkey routes, and the Manage
  account page (`/backoffice/account`, `/name`, `/email`, `/email/confirm`,
  `/password`, plus an optional old password address). Its four pages ship in
  `account_templates/` (package-data) and render inside the tool's own
  `backoffice/base.html` once `install_templates(env)` has run. The tool
  supplies an `AccountKit` adapter: its tables and DB helpers
  (`AccountTables`), its session, pending-login and enrolment cookies, its
  `render` and CSRF hook, its audit recorder, mail module, lockout policy and
  rate limit, and the few policies in which the two pilot tools differed
  (`error_status`, `password_change_checks_confirmation`,
  `password_form_required`, `must_change_url`, `legacy_password_path`,
  `AccountPageLayout`), each documented as deliberate or as an accident kept so
  that adopting the kit changes nothing. The kit names no tool; a test checks.
  Moral Mirror and Drawbridge adopt it; the other seven are untouched.
  `ACCOUNT_MESSAGES` / `ACCOUNT_ERRORS` are the fixed `?msg=` / `?err=` texts.
- **Every kit page answers HEAD as it answers GET.** Mail scanners and proxies
  probe a link with HEAD first, and the address-change confirmation is a mailed
  link. The tools add HEAD in a loop over `app.routes`, which on FastAPI 0.139
  never reaches an included router's routes, so the kit adds it to its own GET
  routes. Found in review: without it each kit page answered HEAD with 405.
- **Identifier checks match the whole name** (`account_kit` and `once`):
  `re.match` with `$` accepted a trailing newline (`"admins\n"`); both use
  `fullmatch` now. Only tool constants reach them.
- **`testing.account_kit`:** a kit tool answers each kit route exactly once
  (a leftover copy in app.py would silently win or lose) and carries no stale
  or shadowing copy of the kit's templates.
- **`testing.manage_account` reads kit tools where the code now lives:** a
  route body is looked up in the kit when app.py has none, the pages are the
  kit's templates, and the account page's row is followed from the adapter's
  `current_account=`. Tools without the kit are read exactly as before.
- **`tests/test_import_boundaries.py`:** `account_kit` is web plumbing and
  reaches py_webauthn through `passkeys`, by design.
- Tests: `tests/test_account_kit.py` (44): templates parse and keep the
  password-form, CSRF and recovery-code rules; every route driven against
  MySQL tables named like no real tool's, through a stand-in adapter, including
  the passkey one-use rule and a refusing CSRF hook on every POST.
## 1.71.0 — 2026-10-04

- **`adminroutes`: the role-gating check can ask the RUNNING app (FL-082).**
  `assert_live_admin_routes_are_gated(app, prefixes, guards, allow=(),
  guard_dependencies=())` takes the FastAPI app instead of `app.py`'s text: it
  walks every route the app dispatches — routers included, prefixes applied —
  and reads the handler's source wherever it is written. "Gated" means what it
  meant: a declared guard string in the handler, not narrowed by an `and`; the
  live check also accepts a declared guard DEPENDENCY on the route, its router
  or the app. Why: a route that moves out of `app.py` into a router module does
  not fail the text check, it silently leaves it. OrgDesignSim, which split its
  `app.py` into router modules the same day, uses the live check; the
  source-level `assert_admin_routes_are_gated` is unchanged for the other eight.
  New helpers: `app_routes(app)` (every dispatched APIRoute with its effective
  path, methods and dependencies), `live_admin_routes`,
  `unguarded_live_admin_routes`. Tests: `tests/test_adminroutes_live.py`,
  including the mutation (an ungated route in an included router is refused).
- **`testing.fleet_baseline` walks included routers.** `walkable_get_routes`
  looped over `app.routes` and kept the APIRoutes; on FastAPI 0.139
  `include_router()` adds ONE node holding the router, so every included route
  was invisible to the walk — the shared legal pages in all nine tools, and
  every route of a tool whose routes live in routers. It now uses
  `adminroutes.app_routes`. **Effect on every tool when its pin is bumped:** the
  "every parameterless GET answers" and "anonymous is kept out" walks now also
  request the legal pages (`/impressum`, `/legal-notice`, `/privacy`,
  `/cookies`, `/terms`, `/legal`, `/imprint`, and `/de/privacy`, `/de/cookies`
  where served).
- **`testing.manage_account`: `APP_SOURCES`.** A tool may list its source files
  (default: `app.py` alone, as before); handlers are found by route in
  whichever listed file holds them, `@router.<verb>(...)` as well as
  `@app.<verb>(...)`, and never read across a file boundary.
- **`testing.passwords`:** the three server-side checks accept one path or a
  list of paths.

## 1.70.0 — 2026-10-04

- **`testing.run_lock`: one test run per test database at a time (FL-085).**
  A tool's `<db>_test` schema is written by its suite, and on the owner's Mac
  also by the candidate matrix, the browser gate, the coverage diagnostic and
  the mutation probe, from several sessions at once. Two Layoff suites started
  together failed 9 to 12 tests each, a different set every time, and passed
  on a rerun. `hold_the_test_database(session)`, called from a conftest's
  `pytest_sessionstart`, holds the MySQL named lock
  `phronon-test-run.<DB_NAME>` on a connection of its own until the process
  ends; a second run waits and says so (`PHRONON_TEST_RUN_WAIT`, default
  600 s), then stops red before its first test. No DB_NAME or no reachable
  database: no lock, and the run goes on as before. MySQL drops the lock with
  the connection, so a killed run leaves nothing behind. No pytest import.
- Tested against real MySQL, including a real pytest run that is stopped
  (exit 2, no test ran, the reason printed) and a holder killed with SIGKILL.

## 1.69.0 — 2026-10-04

- **Each tool owns its legal content.** New `legal_content.py`:
  `load_legal_config(tool_key, path)` reads a tool's own
  `legal_content/notice.json`, checks it (schema version, the tool's key,
  every required field and type, no unknown fields, English everywhere and
  German wherever the tool serves German except the source credits, the
  cookie tables' shape and order, an explicit notice version) and returns a
  fresh object. `build_legal_router(key, config=...)` and
  `render_legal(..., config=...)` render from it; one loaded object feeds both
  the pages and the notice version an app records. A broken file stops the app
  at startup. Why: 13 of the last 39 releases changed `legal_conf.py`, 8 of
  them nothing else, and each was a fleet release for one tool's sentence.
- **Backward compatible.** Without `config=` the router still reads
  `legal_conf.TOOLS`, now FROZEN (a test fails on any change to it) for tools
  that have not migrated and for rollbacks. All nine published notices render
  byte for byte as before (72 pages compared, incl. Decision Room).
- **`testing.legal_content.LegalContent`:** the content checks that ran here
  over all nine entries (forbidden strings, Impressum, Art. 13 essentials,
  German tables, promise counts, session lifetimes) now run in each tool's own
  suite against its own file.

## 1.68.0 — 2026-10-03

- **Drawbridge notice `2026-10-03-db-comparison` (TO DO DB-003, owner-approved
  wording).** The research-row bullet in the retention section now says what a
  kept row is used for: it counts toward the "All previous responses" totals an
  educator can open next to their own session's results; no single response is
  shown and small gender/age groups are hidden. Wording only; archived in
  `CONSENT-WORDING-ARCHIVE.md`.

## 1.67.0 — 2026-10-03

- **The backoffice nav bar grows instead of clipping** (`backoffice-nav.css`).
  The bar had a fixed 58px height and only the phone rule (≤720px) let it
  grow, while its links wrapped. Between 721px and about 1200px a tool with
  many links stacked them in two or three 58px rows centred in a 58px bar:
  Whiteout at 1024px showed four links above the viewport and one below the
  bar; Polarity Profiler, Layoff and Inequality did the same at 800px. Live
  since the shared nav (29 July). The bar is now `min-height` with
  `flex-wrap`: the account area drops to a second row first, then the links
  take a row of their own. A bar that fits stays exactly 58px. On a wrapped
  bar `scroll-padding-top` is larger so keyboard focus is not hidden under it.
- **Phones: a long account address no longer pushes "Log out" off the
  screen.** The account row may shrink and cuts the address with an ellipsis.
- Gate: `server-ops/browser_submit_check.py` measures every nav control at
  800, 1024 and 1180px, with the real and with a long account address.

## 1.66.0 — 2026-10-03

- **A process holds its release's `.release` file open** (`_RELEASE_MARKER`),
  so `server-ops/common_release.sh status` reads the release each worker
  ACTUALLY loaded from /proc/<pid>/fd instead of inferring it from start
  times. A checkout or a wheel has no `.release`; nothing is opened.
- **CI runs the DB-backed tests against MySQL and they may not skip.** The
  workflow has a MySQL service and sets `PHRONON_REQUIRE_DB=1`;
  `tests/conftest.py`'s `test_db` fixture fails instead of skipping there.
  Until now the tests proving the passkey one-use rule and `once()` under real
  row locks skipped on every CI run. `mysql-connector-python==9.7.0` joins
  requirements-test.txt (the fleet's version).

## 1.65.0 — 2026-10-03

- **`testing.repair_contract`** (contract version `2026-09-25`): the README's
  repair contract as three assertions each tool runs on its own routes:
  `assert_refusal_changes_nothing` (snapshot every row the route could touch,
  attempt, require a refusal, compare), `assert_audit_never_names` (no
  participant address in ANY column of the audit rows; the educator may be
  named), `assert_page_never_shows` (a value promised private appears nowhere
  in the page, hidden fields included). Shared as behaviour, not code: each
  tool keeps its routes, SQL and audit actions. First use found Layoff writing
  participant addresses into three audit actions.
- **`NEW-TOOL.md` and `examples/minimal_tool/app.py`:** how a new tool stands on
  this package (what to import, what stays in the tool, the seven steps, and
  what the review decided must stay local). The example imports no tool's code
  and `tests/test_minimal_tool.py` runs it (headers + CSP nonce, the shared
  legal pages, CSRF on a POST, the Host check, and that it loads no tool
  module), so a wiring change here breaks the example's test, not the next new
  tool. No runtime code changed.

## 1.64.0 — 2026-10-03

- **One release per process.** On first import the package resolves its own
  location (`__path__`, `__file__`) through any symlink. On the server
  `/var/www/phronon_common` becomes a symlink to an immutable release
  directory (`server-ops/common_release.sh`); with this, a worker's later
  imports and every template it reads come from the release it started with,
  however the symlink moves. Before, a worker loaded part of one version at
  startup and the rest, lazily, from whatever the shared checkout held later.
  A checkout or a wheel is unaffected (the path is already real).
  New test `tests/test_release_pin.py` swaps a symlink under a running process.

## 1.63.0 — 2026-10-03

Boundary cleanups from the commons review of 3 October 2026. No behaviour
changes; every old import keeps working.

- **`mail_diagnostics`** is the live sample-mail harness, moved out of the test
  kit: eight production scripts (`scripts/send_test_emails.py`) imported
  `phronon_common.testing.mail_harness`, so a test-helper change could change
  what a production script loads. `testing.mail_harness` is now the SAME
  module object under its old name (a `sys.modules` alias, not a re-export),
  so patching through either name patches the code that runs.
- **`request_ip`** holds `client_ip` and `default_trusted_proxies`, with no web
  framework import. `audit` took `client_ip` from `rate_limit`, so writing an
  audit row loaded FastAPI and Starlette's middleware. `rate_limit` and
  `audit` re-export the identical objects.
- **`account.EMAIL_CHANGE_HOURS`**: the address-change lifetime moved from
  `emails` to the account policy it belongs to; `emails` imports it (and
  `emails.EMAIL_CHANGE_HOURS` still answers). Account policy no longer depends
  on the mail module.
- **`hosts`** reads the tool's domain from `registry` instead of `legal_conf`.
  Same answer: `server-ops/tool_registry_check.py` fails when the two disagree.
- **New test `tests/test_import_boundaries.py`** imports every module alone in
  a fresh interpreter and fails when a production module loads the test kit,
  a non-web module loads FastAPI/Starlette, anything but `passkeys` loads
  py_webauthn, or `mail_diagnostics` loads anything outside the stdlib.

## 1.62.0 — 2026-10-03

Two guarantees tightened after a review of the shared code (3 October 2026).
Each has a test that failed before the change.

- **A passkey challenge signs in once.** Deleting the challenge cookie did not
  stop a replay: whoever held a copy of the cookie and the signed answer could
  send both again within five minutes, and synced passkeys (iCloud, Google)
  keep no counter that would refuse it. Verified in all nine tools before the
  fix. The cookie now carries its issue time (`open_sealed_challenge`), and
  `record_sign_in(get_db, passkey_id, sign_count, issued_at)` stores the use
  with ONE conditional UPDATE that succeeds only if the challenge was issued
  after the passkey's last use. No new table, no migration. Tools must call it
  in place of their own `UPDATE passkeys SET sign_count …` and refuse the
  sign-in when it returns False. `open_challenge` is unchanged for
  registration. A challenge issued in the same second as the passkey's last
  use is refused (whole seconds; no person is that fast), and cookies sealed
  by 1.61.0 are refused once, as if expired.
- **`once` re-arms only what it claimed.** With several keys it claimed in
  one UPDATE that could not say which rows it had won, so a failed send
  released every row, including rows another worker had claimed and was
  still mailing about. It now claims key by key in one transaction (sorted,
  so overlapping batches cannot deadlock) and releases only its own rows. The
  module docstring now says what it does not promise: a crash after claiming
  sends nothing, and an unknown send outcome may be sent again.

## 1.61.0 — 2026-10-03

- **Polarity Profiler loses the old name below the waterline (PP-004, owner
  3 October 2026).** `registry` PP entry: `service` and `server_path` are now
  `polarity-profiler` / `/var/www/polarity-profiler`, and `legacy_domains` is
  empty: `lsr-profiler.org` and its redirect are retired (no QR posters in use).
- **PP notice `2026-10-03-pp-name`.** The provenance line says "The Polarity
  Profiler framework…" instead of "The LSR framework…", and the cookie table
  names the renamed two-factor cookies `pp_pending_totp` / `pp_pending2fa`
  (EN and DE). Wording only; archived in `CONSENT-WORDING-ARCHIVE.md`.
- Comments and docstrings say Polarity Profiler where they said LSR.

## 1.60.0 — 2026-10-03

- **One set of entry addresses (owner's decision).** `registry.BACKOFFICE_LOGIN`
  (`/backoffice/login`) and `registry.BACKOFFICE_DASHBOARD`
  (`/backoffice/dashboard`) for the eight teaching tools, `HUB_LOGIN` /
  `HUB_DASHBOARD` (`/admin/login`, `/admin`) for the hub, and
  `ToolIdentity.login_path` / `.dashboard_path`. Until now two tools signed in
  at `/backoffice` (and 404ed the login address), two listed sessions away from
  the dashboard address, and two 404ed `/backoffice`; every server-ops script
  kept its own table of who was where.
- **Test kit:** `FleetBaseline.check_the_entry_addresses_are_the_fleet_ones`
  (signed out: the login page answers at the fleet address with a password
  field; `/backoffice`, `/backoffice/` and the dashboard address all lead to it).
  `LOGIN_PATH` / `LOGIN_POST` now default to the registry value.

## 1.59.0 — 2026-10-02

- **Passkeys (FL-065).** New `passkeys.py`: the only caller of py_webauthn
  (`webauthn==3.0.1`, now in the `web` extra). Owner's decisions: a passkey signs
  in on its own (no password, no code) and counts as two-factor, so every
  ceremony requires user verification; password + code stays the fallback;
  administrators still enrol an authenticator app. Discoverable credentials,
  attestation `none`, relying party = the tool's own host. The challenge lives
  in a signed 5-minute cookie (`passkey_challenge`) bound to its purpose. New
  shared script `passkeys.js` (all nine) wires the account-page and login-page
  blocks by data attributes. `testing/soft_authenticator.py` is a software
  authenticator with a real P-256 key, so each tool's route tests run the real
  verification.
- **Mail:** `send_two_factor_confirmation` gains `passkey_added` and
  `passkey_removed`; their wording explains what a passkey can do instead of
  reminding about recovery codes.
- **Legal:** every notice lists passkey data under educators (EN; DE for Layoff,
  Polarity Profiler and Whiteout) and the `passkey_challenge` cookie;
  `last_updated` 2026-10-02 everywhere. `notice_version` unchanged: nothing about
  participants changed.
- **`backoffice-core.css`:** `.bo-passkeys` list and `.bo-inline-form`.
- **Test kit:** `manage_account` now fails a template that lists recovery codes
  without the download lock (FL-066 deleted the last unlocked list, on all
  eight account pages), and resolves `{{ … }}` placeholders in form actions to
  route parameters.

## 1.58.0 — 2026-10-02

- **Recovery codes must be downloaded before the user can continue.** New shared
  script `recovery-codes.js`, shipped to all nine tools through
  `shared_assets` (the hub included). On the page that shows freshly made
  recovery codes it adds a Download button that saves them as
  `<tool>-recovery-codes.txt`, and it keeps the "I have saved my recovery
  codes" button locked until the download has happened. Modelled on GitHub's
  enrolment, at the owner's request; Download is the only unlock (owner's
  choice, copying does not count). The file is built in the browser from the
  codes on the page, so nothing serves the codes a second time. Without
  JavaScript the button is never locked.
- **`emails.send_two_factor_confirmation(..., event)`**: one mail for the three
  changes an account holder makes to their own two-factor: `enabled`,
  `replaced` (new authenticator) and `codes_regenerated`. It asks them to check
  that the codes are saved, points to the account page to make new ones (the
  fleet cannot show codes again, unlike GitHub), and doubles as the "this was
  not you" alarm. Never carries a code or the secret. A failed send is logged
  with the domain only and never raised.

## 1.57.0 — 2026-10-01

- **`once`: a background side effect happens at most once, however many
  workers run the job.** Every tool runs its background jobs in each uvicorn
  worker, and the workers start them together after every restart. On
  1 October Drawbridge mailed an educator the same retention warning twice,
  0.17 s apart: it sent first and stamped afterwards. Controversy Generator
  and Moral Mirror had the same code, and Polarity Profiler sent all four of
  its background mails that way. Whiteout had found and fixed the race on
  25 August, and the fix stayed in Whiteout.

  `once.once(get_db, table, column, keys, action, mark=…, restore=…)` claims
  the row(s) with a conditional UPDATE, runs the action only if this caller
  changed them, and puts the mark back if the action fails or raises. Marks:
  a timestamp (`NOW`, `UTC_NOW`; "unmarked" = NULL), a value (a deadline, a
  flag; "unmarked" = any other value), over one row or a batch. It reads
  `cursor.rowcount` itself, because several tools' `execute` helpers return
  `lastrowid`, which is 0 for every UPDATE. Every background mail in the
  fleet now goes through it, including in the tools that run one worker.

## 1.55.0 — 2026-09-22

- **`.print-hide` goes back inside `@media print`.** Promoted into
  `backoffice-core.css` on 26 August with the other 228 byte-identical rules,
  it arrived WITHOUT its wrapper: `.print-hide { display: none !important }` at
  the top level of a sheet that loads last, with `!important`. For twenty-seven
  days it hid on screen what it was written to hide on paper.

  Whiteout was the tool that paid: its session page carries the class on
  seventeen wrappers, and the educator lost **Presentation mode**, **Download
  PDF**, **Download charts & tables**, twelve per-chart **Download PNG**
  buttons, and the small-group "best member" figures FL-045 shows the educator
  while withholding them from the room. No other tool uses the class on a page
  that loads this sheet — the join sheets carry it too, but with the correctly
  scoped copy in `share-card.css`.

  Nothing caught it in four weeks of green deploys. Every test asserted the
  buttons were in the HTML, which they were; the dead-rule gate compares rule
  bodies, and the bodies matched — it was the SCOPE that was dropped, and no
  gate read scope. Two now do: `server-ops/fleet_print_scope_check.py` (deploy
  step, refuses a hide-on-paper class that hides outside a print scope, and any
  shared rule promoted out of a media block) and the real-browser journey, which
  asks the browser whether the educator can SEE the three export controls.

  The six tools that also declared the rule locally, correctly scoped, drop
  their now-redundant copy; Inequality and Polarity Profiler load this sheet and
  no `backoffice.css` of their own, which is why the rule stays here.

## 1.54.0 — 2026-09-21

- **`suite_link` becomes `name_suite`, and now covers the Terms text too.**
  Renamed because it never only governed a link: the Terms page names the
  suite twice in its own prose — "<tool> and the other Phronon tools are
  teaching and discussion aids", and "The Phronon name, wordmark and logo …
  are protected works". A property that must not be traceable to its siblings
  was still naming them in the body while the footer stayed quiet.

  With `name_suite: False` those two sentences speak about the property alone.
  Default unchanged; the other nine render exactly as before.

  Found by a test asserting no page on Moral Mirror's Decision Room door
  mentions Phronon — the footer had been fixed in 1.53.0, and the Terms page
  failed anyway. Option B (legal pages indexable, the rest not) makes this
  matter: an indexed page naming the suite is a searchable route back.

## 1.53.0 — 2026-09-21

- **A legal footer can leave out the suite line.** Every property still ends
  its legal pages with "<tool> — part of Phronon"; one that sets
  `suite_link: False` in its `legal_conf` entry gets its own name alone.

  Moral Mirror's Decision Room door is the first to need it. That door exists
  so that naming the study does not shape the answers, and the footer put a
  live link to the hub on every legal page — where the hub describes Moral
  Mirror as "a modular ethics experiment … participants answer framed moral
  dilemmas under randomized conditions". Two clicks from a privacy notice to
  the hypothesis.

  What a reader is owed is the identity of the CONTROLLER, and the Impressum
  names it either way. The brand of the suite is not part of that.

  Default is unchanged, so the other nine properties render exactly as before.

## 1.52.0 — 2026-09-18

- **The full set of sample e-mails goes once a day per tool; later runs that
  day send one canary** (owner's decision). Live sending is not muted and never
  will be — receiving the mail is the proof that delivery works, and one real
  delivery still has to succeed on every run. What this stops is a tool
  deployed several times in one day spending the provider's entire daily budget
  on proving the same thing twenty times over: on 18 September that happened to
  Polarity Profiler, and every further deploy of it failed on
  `450 … Mail send limit exceeded`.

  `send_all(samples, recipient, project_root=...)` consults a `.last-full-mail-send`
  stamp beside the tool's code (git-ignored). Without `project_root` nothing is
  throttled, which is what each tool's `scripts/send_test_emails.py` passes when
  it is run by hand. A full set that had a failure is NOT recorded as done, so
  one bad day cannot leave a tool on canaries with nothing proved.

## 1.51.0 — 2026-09-18

- **`testing.mail_harness.load_project_env` fills gaps instead of overwriting
  the caller — it was repointing test runs at the LIVE database.** The function
  gives a hand-run pytest on the server the SMTP credentials systemd would
  otherwise inject, and it did that by writing every key of the tool's `.env`
  into `os.environ`. `DB_NAME` is one of those keys, and
  `server-ops/run_tests.py` deliberately sets `DB_NAME=<db>_test` before pytest
  starts, precisely so the deploy gate's suite cannot touch production. So on
  the server the first live-mail test in a run silently switched the whole
  process to the production database, and everything after it saw that name.

  Measured the day it was found: in Polarity Profiler, whose disposable-schema
  guards are evaluated per fixture rather than at collection, seventeen
  database-backed tests reported "skipped" on every deploy and had not executed
  on the server for months — inside a green result, because that skip reason was
  permitted until this morning. In the tools whose guards are module-level the
  tests ran instead, and were spared writing to production only because their
  connection pool had been built earlier in the run against the test schema.
  That is luck, and not the sort worth keeping.

  The fix is `os.environ.setdefault`: what the caller set survives, and the mail
  settings the caller does not pass are exactly the ones still missing.
  `tests/test_mail_env_never_repoints_the_database.py` holds it.

## 1.45.0 — 2026-09-05

- **Polarity Profiler's cheap identifiers finish their rename (PP-004).** The
  fleet key becomes `polarity` and the entitlement key `polarity_profiler`;
  `github_repo` becomes `polarity-profiler`. Because the registry is the one
  place that says what a tool is, changing `entitlement_key` here also changed
  the hub's card key, `fleet_client`'s row and the environment variable the
  provisioning guard looks for — `PROVISION_SECRET_POLARITY_PROFILER` — without
  another file being edited.
- **What deliberately keeps `lsr`, recorded in TO DO PP-004:** the systemd unit,
  the server path, the service user, the database and its user — invisible to
  every participant and educator, and a rename costs a maintenance window and,
  for the database, a dump and restore of live participant rows. Also
  `lsr-profiler.org` and its redirect, which printed classroom QR codes point
  at, and the stored `lsr-research-…` / `lsr-notice-ack-…` version strings,
  which are written into participant rows and resolve to archived wording.
- The rollout put the provisioning secret under BOTH names at once so the hub
  and the tool kept talking through the deploy.

## 1.44.0 — 2026-09-04

- **Inequality Explorer's retention promise, corrected (IE-002).** The notice
  said that without research consent "your demographic and reflection answers
  are deleted outright" — true, and incomplete. The RESPONSE itself stayed: the
  session link, the exact timestamp and all ten quintile answers, indefinitely,
  in a cohort of twenty with a named educator. Someone who DECLINED research use
  was left more identifiable than someone who agreed, which is the opposite of
  what a consent question is for.
- It now says: without consent, **the whole response is deleted** — name,
  address, answers, demographics, reflection. With consent, the record is kept
  but cut loose from the session and coarsened to the month, and the
  participant's deletion link keeps working on it.
- `notice_version` for this tool becomes `2026-09-04-ie002`; the other seven
  participant tools stay on `2026-09-04-identity`. Both wordings are in
  `server-ops/CONSENT-WORDING-ARCHIVE.md`, so a stored version still resolves to
  the sentence that was shown.

## 1.43.0 — 2026-09-04

- **`audit.AuditRecorder` — the audit trail, bound once per project.** Every
  tool wrapped `record()` in a private `_audit(...)` supplying its own
  connection factory and, in one case, its proxy configuration: nine copies of
  the same four lines, differing only in the name of the callable they closed
  over. 128 lines of wrapper become 69 lines of binding, and the four distinct
  connection callables and three proxy configurations stay declared rather than
  flattened.
- Keyword-only after the action, deliberately: the wrappers did NOT agree on
  what the second positional argument meant — Controversy Generator's was
  `admin`, everyone else's was `request` — so a shared positional signature
  would have rebound arguments silently. No call site in the fleet passes one
  positionally, which is what made this safe.
- **`provisioning.require_internal_secret()` and `secret_env_var()`.** Seven
  tools guard `/api/internal/schedule` with the same eight lines and spell out
  their own environment variable name (`PROVISION_SECRET_DRAWBRIDGE_DRAMA` and
  so on). The name is derivable from the registry's entitlement key — verified
  against all seven, zero mismatches — which is the same key the hub already
  uses to look the secret up.

## 1.42.0 — 2026-09-04

- **One duration per tool, and the hub reads it** (owner, 4 September 2026).
  The hub's cards and each tool's own /about disagreed about every one of the
  eight, and two of those were contradictions rather than formatting: Layoff
  said 90–120 min on the hub and "~20 minutes" on its own page, and
  OrgDesignSim said ">30 min" against "Multi-week". The owner settled the
  values; `duration` is now a single field the hub chip and /about both read.
  OrgDesignSim's "Multi-week" had been describing the SIMULATED 52 weeks under
  a heading that means real time. Whiteout's "35–90 minutes depending on the
  plan (compact / full / with Group Ranking 2)" loses its plan clause, because
  the hub renders this in a chip.
- **"Students" stays in the audience labels; "participants" is for
  participant-facing text and the backoffice** (owner). The labels say who a
  tool is FOR, which is a different question from what the people in a session
  are called. Two tools had drifted the other way and are corrected; the hub's
  Drawbridge blurb ("student-facing") and Moral Mirror blurb ("students answer
  framed dilemmas") were the only two places the word described the people, and
  those now read as the tools themselves already did.
- **The hub's last two per-tool tables are gone.** `Phronon/app.py`'s card list
  and `Phronon/fleet_client.py`'s FLEET both build from the registry now. They
  were the reason the hub could link Polarity Profiler at its retired domain in
  one file while using the current one in the other, and why its cards
  described five tools in wording those tools had moved on from. The only
  per-tool fact `fleet_client` still owns is which tools have participant
  sessions to report.

## 1.41.0 — 2026-09-04

- **`machine_facing.py` and a populated `ToolPresentation`** (external plan,
  item 3). Every tool assembled its own JSON-LD graphs, `/llms.txt` and About
  context from a private `_TOOL` dict — roughly 560 identical lines across the
  eight, plus nine robots handlers written out by hand. Two of that dict's
  seven keys, `name` and `url`, were never presentation: they are identity, and
  they are gone from the tools entirely.
- **Verified against production, not against a reading of the source.** The 32
  live artefacts — `/llms.txt`, `robots.txt` and the JSON-LD from `/` and
  `/about` for every tool — were captured before the change and the builders
  reproduce all of them byte for byte.
- **The robots builder takes ORDERED rules**, not two lists. The fleet's files
  genuinely differ: six tools and the hub put `Allow: /` first, Drawbridge and
  Layoff put their exclusions first, and the original standard is
  first-match-wins. Reshuffling nine live files to make one function tidier
  would be changing what they say in order to share how they are built. Every
  file comes out unchanged — except one.
- **Layoff Exercise was inviting crawlers into its educator sign-in.** It
  excluded `/admin/` and not `/backoffice/`, and it has both, so it was the one
  property in the fleet whose backoffice was welcome in the index. Nothing
  leaked — the page is behind a login either way — but it behaved unlike the
  other eight and nobody could see it, because robots.txt is read by crawlers
  and not by people. `missing_private_prefixes()` is what found it and what
  keeps it found.
- Each tool carries `tests/test_machine_facing_is_shared.py`: its presentation
  is in the registry, its robots rules cover its own private prefixes, and it
  has not started rebuilding the graph builders.

## 1.40.0 — 2026-09-04

- **`registry.py` — one place that says what a tool IS** (external plan, item
  2). A tool is identified by six strings — fleet key `lsr`, workspace
  directory `polarity-profiler`, GitHub repository `lsr-profiler`, systemd unit
  `lsr-profiler`, entitlement key `lsr_profiler`, brand "Polarity Profiler" —
  and nothing held them together, so code took whichever was nearest. That is
  how a fleet test derived a tool's identity from its checkout directory and
  turned CI red on all nine repositories: GitHub checks `ControversyGenerator`
  out as `controversy-generator`.
- **`ToolIdentity` holds the operational facts; `ToolPresentation` is separate**
  and holds none of them. Deployment mechanics stay in `fleet.conf`;
  `server-ops/tool_registry_check.py` compares the two so they cannot disagree
  in silence.
- **It found two live disagreements on its first run, both the same shape:** a
  RETIRED domain used where the current one belongs. `Phronon/app.py` linked
  Polarity Profiler at `lsr-profiler.org` while `fleet_client.py`, in the same
  repository, used `polarity-profiler.org` — the hub disagreeing with itself
  about one tool. And that tool's sample-mail script built reset links on the
  retired domain. Both corrected. The registry models the distinction rather
  than flattening it: `canonical_domain` is the only address anything may build
  a URL on, `legacy_domains` is what nginx redirects from.
- Names work the same way: `display_name` ("Whiteout Exercise" — notice,
  e-mail, page titles) and `short_name` ("Whiteout" — the hub's card) are both
  accepted where a name is DISPLAYED and neither anywhere else. That asymmetry
  already existed; it is written down now instead of argued about.
- **`FLEET_TOOL_NAMES` is derived from the registry**, not listed a second time.
  A hand-kept copy is how five tools came to be missing a name from the e-mail
  leak check.
- Each tool also carries `tests/test_identity_matches_the_registry.py`, so its
  own CI — where server-ops is not checked out — fails on the push that makes
  its brand or its domain disagree.

## 1.39.0 — 2026-09-04

Guardrail and packaging debt, closed before more is shared (external plan,
item 1).

- **`shared_assets.py` — the front-end manifest moves into the package.** Which
  master exists, where its copy belongs in each tool, and which tools carry it,
  was known only to `server-ops/sync_shared_assets.py`, **which was wired into
  nothing** — not the deploy gate, not any CI workflow. Thirteen masters were
  kept in step by hand. The manifest is here now, and the checking runs in two
  places: `deploy.sh` runs the sync script READ-ONLY (never `--write`: a deploy
  that silently rewrote a tool's static/ would ship an unreviewed asset and
  dirty the other tools' working copies), and every tool's own suite carries
  `tests/test_shared_assets_match.py`, so drift fails on the push that caused
  it rather than at the next deploy.
- **The CSS and JS masters now ship in the wheel.** A tool cannot import a
  stylesheet, so the only way its CI — where the package comes from the pinned
  tag — can compare its copy against the real master is for the master to be
  packaged. `package-data` gained `*.css` and `*.js`.
- **`package_build_check.py` — the clean-wheel gate.** It builds from a COPY of
  the source tree (a leftover `build/` or `*.egg-info` makes setuptools ship
  files pyproject no longer declares — the first version of this gate passed
  while `phronon_common.testing` was deleted from `packages`), asserts every
  module, legal partial and master is inside the wheel, then imports all 34
  modules from an interpreter whose only path to the package is the unpacked
  wheel, run from outside the workspace so the sibling checkout cannot answer
  for it. Proven against both faults.
- **FastAPI, Starlette and Jinja2 are declared** as a `web` extra: `csrf`,
  `legal`, `rate_limit` and `security_headers` import them, and the package
  claimed only `itsdangerous`. The ten pins now install `phronon_common[web]`.
- **`__version__` is derived, not typed.** It read "1.15.1" while the fleet ran
  v1.38.0 — twenty-three tags behind — and the comment sitting next to it
  explained that no gate looks there, which is exactly why it drifted. One
  source now: `pyproject.toml`, which the pin gate already checks against the
  tag.
- **README rewritten** against the actual 34 modules, grouped, with the rules
  and the tag-and-pin ritual. It had said "Moral Mirror is the first consumer,
  migrate the others opportunistically" and pointed at a OneDrive path from
  before the workspace moved.

## 1.38.0 — 2026-09-04

- **The tool is called OrgDesignSim** (owner, 4 September 2026) — the spelling
  on its own logo. `FLEET_TOOL_NAMES` carried "Orgdesignsim", and so did the
  tool's `services/email.py`, its mail subjects, its page titles and the hub's
  fleet listing. All 138 occurrences of the brand across the fleet now read
  OrgDesignSim.
- **What deliberately did NOT change: the identifiers.** The local repository
  directory, the systemd unit, the server path, the database and the fleet key
  stay `Orgdesignsim` / `orgdesignsim` / `orgsim`, exactly as Polarity
  Profiler's service, directory and database stayed `lsr` when it was renamed.
  A dozen gates key their per-tool tables on the directory name; renaming that
  is its own change, with its own migration, not a side effect of a brand fix.
- The signed DPIA determination of 20 August keeps the name it was signed with.

## 1.37.0 — 2026-09-04

- **`testing/mail_harness.py` — the sample-mail harness.** Around each tool's
  own `_send_*` functions, `scripts/send_test_emails.py` carried 130 identical
  lines in all eight: the .env parser, the recipient allowlist, the "are we on
  the server" test, the send/skip/error decision, `send_all` and the CLI. Six of
  the eight were byte-identical; the other two differed only in comment wording.
  The scripts go from 3,320 lines to 2,010.
- Each script keeps a zero-argument wrapper of the same name for
  `load_project_env`, `running_on_server` and `live_sending_status`, because
  conftest and the e-mail contract reach for them on that module, by name. The
  skip reasons are unchanged to the byte: `_ALLOWED_SKIPS` recognises "Local
  working copy" and "SEND_TEST_EMAILS=0", and rewording either fails every
  tool's server run.
- **`FLEET_TOOL_NAMES` now lives with the harness**, which is what puts a brand
  name into a real message; `email_delivery` re-exports it. The scripts import
  it instead of keeping a copy, so the contract's assertion asks for identity
  rather than equality: a tool that goes back to its own copy fails even if the
  copy is correct that day.
- **Two front-end masters move in: `bulk-select.js` and `users-password.js`,**
  now in `server-ops/sync_shared_assets.py`. `bulk-select.js` had drifted into
  FIVE versions, each holding one real feature the other four never received —
  the base engine, Whiteout's `data-bulk-bar` auto-init, Moral Mirror's
  GET/field-name support, and Layoff's `data-bulk-confirm` with its `{n}`
  substitution. The master is the union: every addition defaults to what the
  base engine already did, and the auto-init finds nothing in the five tools
  that bootstrap from a template `<script>`. `users-password.js` had eight
  copies differing by one trailing comment.
- Verified: identical full-suite outcome in all nine; widening the recipient
  allowlist still fails every tool's suite; a drifted JS copy is still reported
  by the sync gate.

## 1.36.0 — 2026-09-04

- **`testing/run_reporting.py` — how a test RUN reports itself.** The last
  114 lines of every conftest.py were byte-identical in eight tools (the ninth,
  the hub, had 43 of them): the allowed-skip list, the hook that collects an
  unrecognised skip, the rule that a skip only fails the run where green is a
  GATE, and the test-summary e-mail. `tests/conftest.py` went from 2,310 lines
  across the fleet to 1,405.
- **The three hooks stay in each conftest**, because pytest finds them by NAME
  in the project's own conftest — and because a tool's own allowed skips belong
  in that project. Several are half of a matched pair with a reason string in a
  test file (Whiteout's `DISPOSABLE_DB_REASON`), and those comments moved with
  them, unchanged.
- Eight of the allowed skips are true in every tool and are `BASE_ALLOWED_SKIPS`
  here; a tool adds its own with `kit.BASE_ALLOWED_SKIPS + (...)`. Two tools —
  Moral Mirror and the hub — add none.
- The hub still sends no test-summary e-mail: it never had that hook, and this
  change does not add behaviour. Worth a decision separately.
- Verified: identical full-suite outcome before and after in all nine, the
  summary mail builds the same subject, body and URGENT headers per tool, and a
  skip with an unrecognised reason still fails the run where green is a gate.

## 1.35.0 — 2026-09-04

- **`testing/fleet_baseline.py` — the floor every tool stands on.** The four
  baseline checks (every parameterless GET route answers, the login form
  round-trips like a person uses it, anonymous visitors are kept out of
  protected pages, the security headers are on the page) were the same 173-line
  file in all NINE repos — the eight tools and the hub — differing in exactly
  three constants: the login path, the login POST path, and the protected
  prefixes. Those stay in each wrapper, which is now 72 lines.
- **This one covers the hub too.** Phronon has no participant flow and no
  password forms, so the five participant-facing kit tests do not apply there,
  but it is a FastAPI app with a login and protected pages like the rest.
  `fleet_testkit_check.py` now checks the baseline file in all nine and the
  other five in the eight tools.
- The checks RETURN a skip reason instead of skipping, because the kit must not
  import pytest; the wrapper owns the pytest verbs, and owns them visibly, so a
  skip is still reported at the line where it happens. `strict_here(__file__)`
  keeps the old rule intact: DB-backed failures are environmental on a laptop
  and behavioural on the server, where the deploy gate is the real run.
- Verified per tool: identical pass/skip outcome before and after, in all nine.
  Two revert checks against Whiteout proved the shared assertions still bite —
  removing `script-src` from the CSP argument, and adding an unguarded GET route
  under `/backoffice/` — and two more proved the gate catches a deleted wrapper
  and a forked one.

## 1.34.0 — 2026-09-04

- **`testing/email_delivery.py` — the e-mail contract.** 244 of each tool's
  ~330 lines were identical once the tool's own name and domain are
  substituted: the SMTP capture, the password-reset assertions, the sampler
  configuration and the live send. What stays local is the tool's name, its
  sender address, and the mail TYPES only it has.
- **It fixes a live defect, not only duplication.** `FLEET_TOOL_NAMES` existed
  in eight copies and **five had drifted**: they omitted "Whiteout Exercise"
  and repeated the tool's own name instead. The leak check is
  `[n for n in FLEET_TOOL_NAMES if n != TOOL_NAME]`, so those five had silently
  stopped checking for a Whiteout brand leak — the exact class of bug the check
  exists to catch. The canonical list lives here now; the five scripts are
  repaired, and a new assertion compares each script's list with this one, by
  NAME rather than order, so it cannot drift again.
- The seven parametrized "outside address" cases became one test that names
  every address that got through, rather than stopping at the first. That is
  why each tool collects five fewer tests: minus six from the collapse, plus
  the new fleet-list assertion. No assertion was lost.

## 1.33.0 — 2026-09-04

- **`testing/manage_account.py` — the Manage account contract.** 309 lines
  copied into eight tools in four versions; the four differed in exactly three
  things. Two are real and stay overridable: which template holds the backoffice
  nav (`base.html`, or `components/navbar.html` in Controversy Generator and
  Inequality), and which route resets another account's two-factor (Layoff
  administers accounts under `/admin/educators`, not `/backoffice/users`).
  - The third difference was **`NAME_FIELD`, which no copy has ever read** —
    Polarity Profiler was maintaining a different value for a knob nobody used.
    Dropped rather than carried forward.
  - Shipped as mixin classes so each tool subclasses them and keeps the ten
    original test groupings, and their incident docstrings, in its own suite.
    29 tests before, 29 after, in every tool.
- `server-ops/fleet_testkit_check.py` covers this file too: a tool that deletes
  it, or forks the route/SQL helpers back into itself, fails the deploy.

## 1.32.0 — 2026-09-04

- **`phronon_common.testing` — the fleet test kit.** The cross-cutting tests
  were copied, not shared: three were byte-identical in all eight tools, so a
  fix to one missed seven and a ninth tool would start with none of them. The
  password policy checks (server and template halves) and the fetch/CSRF
  scanner now live here as plain functions that raise AssertionError; each
  tool keeps a thin wrapper that points them at its own root.
  - **Nothing here imports pytest**, at module level or inside a function, so
    the kit costs every production venv nothing. The pytest wiring —
    parametrize, ids — stays local, which is also what keeps each tool's own
    CI running the check. `test_no_dead_or_undefined_code.py` over
    `undefined_names.py` was already built this way; this generalises it.
  - Genuinely per-tool declarations stay per-tool: `TOKEN_READ_FROM`,
    `ACCEPT_JSON_REQUIRED`, `CSRF_SCOPE_PREFIXES`, and whether the CSRF drift
    check reads the tool's own `app.py` or, for the three tools on the shared
    middleware, `phronon_common.csrf` resolved BY IMPORT.
  - Gate: `server-ops/fleet_testkit_check.py`, which fails a deploy if a tool
    deletes one of these tests or forks the scanner back into itself.
- **Packaging: the subpackage needed its own `package-dir` entry.** With only
  the root mapping, `pip wheel` produced a wheel containing no
  `phronon_common/testing` at all and said nothing — the tools would have
  imported the kit from the sibling checkout locally and failed in CI, which
  installs from the tag. Verified by unzipping the wheel and importing it from
  a clean venv, not by reading the config.

## 1.31.0 — 2026-09-04

- **The eight participant notices, corrected against what the code does.**
  `notice_version` `2026-09-04-identity` on all eight. An external review of
  the identity and retention waves found four notices describing something
  other than the running system, and this is the wording half of the fix
  (`server-ops/CONSENT-WORDING-ARCHIVE.md` carries the full per-tool record):
  - **Polarity Profiler (German)** — the erasure section still offered the
    report page as a deletion route, removed by migration 023; never named
    `/withdrawal-link`; and claimed no identifier survives the anonymisation
    deadline, which is untrue for a participant who consented to research use.
    It is now a translation of the English rather than an older text beside it.
  - **Inequality Explorer** — the retention section said a withdrawal "has to
    reach us before" the deadline while the erasure section on the same page
    said the participant's own link keeps working afterwards. Both are now
    true and distinguishable. The cookie table also gained `withdraw_once`
    (5 minutes), which was live and unpublished.
  - **OrgDesignSim** — the pass is 8 hours, not 24, in both places the notice
    said 24. The implementation moved with the fleet cookie in 1.30.0.
  - **Whiteout** — the erasure section named no recovery route, so a
    participant who lost the 7-day warning mail had none. It now points at
    `/withdrawal-link` in both languages.
  - **Moral Mirror** — new retention bullet: answers from an abandoned
    activity are deleted when the 8-hour pass expires (owner's decision).
  - **Layoff, OrgDesignSim, Whiteout** — the provision sections now say what
    the required address is for, and that it is used for nothing else.

## 1.30.0 — 2026-09-03

- **The eight participant notices, for the fleet identity mechanism.**
  `notice_version` `2026-09-03-identity` on all eight (the hub, which has no
  participants, is untouched). Every participant cookie table now publishes
  ONE cookie at **8 hours** carrying a random identifier and nothing else;
  the rows for cookies that carried answers, a submission reference or a raw
  withdrawal token are gone, because those moved to the server. Drawbridge
  gains a `drawbridge_csrf` row, separate from the pass so the deletion form
  still works when there is no pass left. German tables moved with the
  English ones (Layoff, Polarity Profiler; Whiteout already published 8 h).
- **Erasure rewritten for the five tools whose deletion route is new or
  changed** (Inequality, Layoff, OrgDesignSim, Moral Mirror, Polarity
  Profiler): a link the participant holds, replaceable at
  `/withdrawal-link` where an address exists, that keeps working for as long
  as any record of theirs exists. Polarity Profiler's says plainly that the
  report link is only a report link — it no longer deletes anything.
  Moral Mirror's states its two declared exceptions: no replacement is
  possible, and nothing per person survives the deadline.

## 1.29.2 — 2026-09-03

- **`RESUME_TOKENS_DDL` no longer pins a charset.** `DEFAULT CHARSET=utf8mb4`
  means utf8mb4_0900_ai_ci on MySQL 8 and overrides a database that is
  utf8mb4_unicode_ci — so the table disagreed with the one it references and
  comparing the two columns raised 1267 inside a sweep that swallows its own
  exceptions. The table now inherits its database's collation, and the comment
  states the rule: a tool that JOINs must name the collation to match the
  referenced TABLE, not the database.

## 1.29.1 — 2026-09-03

- `ParticipantCookie.mint()` — the signed cookie value without a response to
  set it on. Every tool's tests need to hand a TestClient a valid participant
  cookie; the alternative was eight copies of a reach into the private signer,
  which is also eight tests that keep passing after the signing rule changes
  under them. `set()` now goes through it, so the two cannot diverge.

## 1.29.0 — 2026-09-03

- **`participant.py` — the fleet participant mechanism** (owner's decision,
  3 September 2026): random participant id, the signed 8-hour resume cookie
  (`ParticipantCookie`), hashed withdrawal tokens with the rotation rule,
  one-time 30-minute resume links (`issue/peek/spend_resume_token` over the
  tool's own DB callables, shared DDL), the typed confirmation word in every
  accepted locale, the 10-per-5-minutes withdrawal rate limit. Additive —
  nothing changes for a tool until it adopts it.
- `emails.py`: `send_participant_resume` and `send_withdrawal_link`, the two
  participant mails the mechanism needs, worded once.

## 1.28.3 — 2026-09-03

- **Inequality Explorer and OrgDesignSim notices: the fleet retention clock.**
  Both tools converged on the owner's contract (FL-056): one deadline per
  session, 30 days after the first close or after the last response /
  completed run; educator warned 14 days ahead, participants 7; three 30-day
  postponements; a session nobody joins deleted at 90 days; reopening or
  closing again never moves the anchor. Inequality was 30 days after EACH
  response (a shortening for nobody, a per-session date for everyone);
  OrgDesignSim was 90 days after EACH run's completion (a SHORTENING — see
  the deploy note in `server-ops/DELETION-JOBS.md`). `notice_version`
  `2026-09-03-retention` on both; erasure paragraphs name the same date.
  Header table brought up to date for Inequality, PP and OrgDesignSim.

## 1.28.2 — 2026-09-03

- `backoffice-core.css` declares the `--bo-*` palette, radii and font itself
  (Whiteout's values). Polarity Profiler's dashboard shipped with invisible
  buttons because its base never loaded the sheet that declared the tokens the
  shared rules read; Inequality had the same hole. The shared sheet loads last,
  so these values now apply to every backoffice, including Moral Mirror's own
  warm palette, which the owner's dashboard rule overrides.

## 1.28.1 — 2026-09-03

- **The dashboard vocabulary** (owner's decision from eight screenshots:
  Whiteout's dashboard is the fleet's). `backoffice-core.css` gains, verbatim
  from Whiteout, `.btn` and its `-primary/-secondary/-danger/-sm/-link`
  variants with hover states, `.bo-page-header`, `.code-chip`, `.badge-test`,
  `.bo-table` hover and test-row tints, the `.table-*` controls, and the
  width decision the 26 August note left open: `.bo-content` is 1320px
  everywhere. Load order is settled with it — this sheet loads LAST in every
  backoffice base. Gate: `server-ops/fleet_dashboard_check.py`; standard:
  README §3 "The dashboard has one shape". (v1.28.0 is the same stylesheet
  tagged a minute early, before `pyproject.toml` moved; nothing pins it.)

## 1.27.2 — 2026-09-02

- English legal templates: `_controller.html` "cross-class research use" →
  "cross-session", `_logging.html` "anonymising class data" → "session
  data". Same finding as 1.27.1, other language; found on the live
  Inequality notice. Templates only — read from disk, no restart needed.

## 1.27.1 — 2026-09-02

- German legal templates: `_controller.html` and `_logging.html` said
  "Lehrende" for the educator; the fleet word is "Lehrperson" (README §9).
  Found on the live PP notice minutes after 1.27.0 went out — the fleet
  vocabulary gate scans the tools' templates, not this package's.

## 1.27.0 — 2026-09-02

- **The container is a SESSION, fleet-wide** (owner's decision, README §9).
  `legal_conf.py`: every one of the nine notices says *session* where it said
  class, survey, scenario or "class/session"; German says *Session* (not
  Kurs / Sitzung / Klasse) and *Lehrperson* (not Lehrende / Moderierende); the
  participant cookies are "participant tokens", no longer "session tokens",
  and OrgDesignSim's retention list no longer uses "sessions" for three
  different tables. **Every tool's `notice_version` is now `2026-09`**, set
  explicitly per block (Controversy Generator, Inequality, OrgDesignSim and
  the hub had inherited the fleet default until now — CG-011). The fleet
  default `NOTICE_VERSION` and `LAST_UPDATED` move with it. The consent and
  acknowledgement wordings that changed in the tools are archived in
  `server-ops/CONSENT-WORDING-ARCHIVE.md` under the same date.
- `svg-charts.js`: the band label reads "everyone in the session ranked
  between …" (was "the whole class …"). Synced to the six tools that load it.
- `joincode.py`, `audit.py`, `share-card.css`: comments only — the `class_*`
  audit action names and the `.share-class-code` selector are identifiers and
  keep their names; the docstrings now say so instead of listing per-tool nouns.
- `tests/test_locale_promises_match.py` follows the wording ("small session" /
  "kleinen Session").

(1.25.0 — `joincode.validate_typed_code`, and 1.26.0 — `retention_heartbeat`,
both 1 September 2026, shipped without a changelog entry; see git tags.)

## 1.24.0 — 2026-08-25

- **Whiteout notice `2026-08-o`**: the required participation box is an
  acknowledgment, not consent. The record bullet ("Your consent, as a
  record — that you ticked the box to take part") described the required box
  as consent that could not be refused without losing the class — the EDPB
  ambiguity flagged by the 25 August external review. It now reads "Your
  acknowledgment and consents, as a record", states that participation rests
  on the legitimate interest named above, and scopes Art. 7(1) to the
  genuinely optional boxes. Both locales; Whiteout's checkbox wording moves
  in the same change (`wo-ack-2026-08-25`) and both are archived in
  server-ops/CONSENT-WORDING-ARCHIVE.md.

## 1.23.0 — 2026-08-25

- **Cache headers are method-aware** (external review, 25 August 2026): the
  public-path allowlist now applies only to GET/HEAD. Responses to POST and
  every other state-changing method are `no-store` regardless of path —
  previously the response to `POST /join`, which can echo the e-mail address
  the person just typed, went out with no cache header because `/join` sits
  on the public list. No response to a state-changing method is ever
  cacheable in this fleet; they are all per-person by construction. New
  `tests/test_security_headers.py` pins both directions (public GET stays
  cacheable, POST on the same path does not).

## 1.22.0 — 2026-08-24

- Whiteout notice **2026-08-n**: the what-had-your-group-decided question is
  asked in **every session** once the group's ranking agreement is final — no
  longer only in sessions running the optional second round — and its
  per-group counts gained an audience: they may now also appear in the **class
  results handout**, not only on the projector. The bullet stops scoping the
  question to the optional round and says both, in both languages.

  Same field, same basis, same storage, still never beside a name, still not
  part of the research data. What changed is *when the question is asked* and
  *who may see the counts afterwards* — both are things a participant weighs
  when deciding how honestly to answer, so both belong in the version they are
  stamped with. Whiteout's participant-facing wording (`gr2.strategy_privacy`)
  moved in the same change; the private-lean bullet is untouched (its counts
  stay out of the handout).

## 1.21.0 — 2026-08-20

- Whiteout notice **2026-08-m**: the prediction and the winter question moved
  from the ranking screen to the one after it, so the two bullets that said
  "when you send your ranking" and "on the same screen" now say where the
  questions actually are.

  Nothing about the data changed — same fields, same basis, same storage on the
  identifiable participant row rather than behind the demographic consent. A
  notice that describes a screen has to be right about which screen.

## 1.20.0 — 2026-08-20

- Whiteout notice **2026-08-l**: the two tables of private counts — what each
  group thought it had decided, and what each member would privately have done
  — may now be shown to the class on the projector, so the bullets stop saying
  "shown to your educator only" and say who else may see them, in both
  languages.

  The counts themselves did not change. The AUDIENCE did, and that is the part
  a notice describes: a group of six that answers unanimously is six people's
  private answers on a wall, so both bullets now say plainly that a unanimous
  group can be read off the counts. Whiteout's participant-facing wording moved
  in the same change. Nobody had answered either question outside the demo
  classes and the owner's own test class when this shipped.

## 1.19.0 — 2026-08-20

- Whiteout notice **2026-08-k**: the private stay-or-go question asked before
  the second round enters the stored-data list, in both languages.

## 1.18.0 — 2026-08-20

- `tests/test_locale_promises_match.py`: a promise made in one locale must be
  made in the other. Found two bullets missing from the Polarity Profiler's
  German notice on the first run.

## 1.17.0 — 2026-08-20

- FL-036: `[hidden]` hides everywhere — an author `display` rule no longer
  beats it. FL-037: `assets.py`, content-hash cache-busting, so a deployed
  change cannot be masked by a stale cached file.

## 1.16.0 — 2026-08-20

- `csv_download`: the four things an export must do, in one shape (FL-022,
  cheap half).

## 1.15.1 — 2026-08-19

- `max_age_for` documents why it fails towards the LONGER session, and what
  that costs. Docstring only; no behaviour change, so no tool needs restarting
  to pick it up.

  It matters because the asymmetry reads as a bug to whoever finds it next: an
  unrecognised role gets the educator limit, which means a mistyped key
  (`row.get("Role")`) is indistinguishable from an empty role column and
  answers six hours while looking like working code. The trade is deliberate —
  strictness here would cut every educator to three hours the moment a role
  column went empty mid-class — and the key is therefore checked at the CALL
  SITE by `server-ops/fleet_session_length_check.py`, which reads the argument
  of every call to this function with `ast`.

## 1.15.0 — 2026-08-19

- **A tool that declares a locale publishes its cookie table in that locale.**
  `cookies_de` beside `cookies` for Layoff, Polarity Profiler and Whiteout —
  same cookies, same order, German purpose, lifetime and audience.
  `_cookie_table.html` picks by `lang`, with **no fallback to English**: the
  environment runs `StrictUndefined`, so a German page without the table raises
  instead of quietly serving the wrong language.

  The German pages had printed a German heading row over English cells since
  they were built. That was survivable while the lifetime column held "4 hours"
  — a number reads in any language — and stopped being survivable on 19 August,
  when it became "6 hours (educators) / 3 hours (administrators)". The gap did
  not grow; the content grew into it.

- **New `legal_conf.lifetime_seconds()` and `LIFETIME_SECONDS`, knowing English
  AND German units.** This parser used to live in `server-ops/closing_audit.py`,
  which now imports it. It belongs next to the sentences it reads: a new locale
  adds its unit words to one table, and every reader of the published text
  learns them at once. An unrecognised unit makes a cell parse to nothing, which
  SKIPS the row rather than failing it — a typo in "Stunden" would delete a
  check, not break one, which is why both languages are spelled out in full.

- The German word for an educator is **Lehrperson** (owner). Whiteout said
  *Kursleitung*, Layoff said *Lehrperson* — the same drift "facilitator" vs
  "educator" was in English, surviving as long because each notice reads
  consistent on its own. Audience column: *Teilnehmende*, *Backoffice*, *alle*.

- New `tests/test_cookie_tables_de.py`, written for the tenth tool rather than
  the three that exist: adding `"de"` to a tool's `languages` without
  translating its table fails six tests. It also pins the pairing that decays —
  identical cookie names in identical order, and lifetimes that parse to the
  same seconds in both languages.

- `notice_version` unchanged again: being shown the same promise in your own
  language is not a different promise. `last_updated` moves.

## 1.14.2 — 2026-08-19

- **Whiteout's published notice says "educator", not "facilitator"** (owner,
  19 August 2026). It was the only tool in the fleet using the other word, in
  23 places on its own privacy and cookie pages, while the other eight say
  "your educator" and Whiteout's own `admins.role` column has stored
  `'educator'` all along. Nothing about who that person is or what they can see
  changed — same role, same permissions, same promises.

- `notice_version` deliberately unchanged. It is stamped on each participant's
  record to say which notice they were shown, and a synonym does not change
  what they were told; bumping it would put a "something changed" signal in
  every future record and a no-op entry in the wording archive.

- The German text is NOT touched here: it says *Kursleitung* where Layoff says
  *Lehrperson*, which is the same drift in the other language and needs the
  owner's sign-off before it moves. (Approved and done in 1.15.0, below. The
  first draft of this line cited "TO DO FL-032" — a number already held by the
  skip-link defect; the item never needed one, it was approved the same day.)

## 1.14.1 — 2026-08-19

- `pyproject.toml` was left at 1.13.40 when v1.14.0 was cut, so the tag
  installs as the wrong version — the exact drift the comment in that file
  warns about, caught by `deploy.sh`'s pin gate before anything reached the
  server. **v1.14.0 is superseded: pin this one.** The tag was not moved,
  because CI on all nine tools had already installed from it and a tag that
  names two different trees is worse than a tag nobody should use.

## 1.14.0 — 2026-08-19

- **Session length now depends on the role: educators 6 hours, admins and
  owners 3.** New in `sessions.py`: `EDUCATOR_SESSION_MAX_AGE`,
  `ADMIN_SESSION_MAX_AGE`, `MAX_SESSION_AGE` (the ceiling — build signers with
  it), `is_privileged()`, `max_age_for(role)` and `session_age_ok(signer, raw,
  role)`. Role spellings are compared case-insensitively, and an unknown or
  empty role gets the LONGER session, which is the behaviour it had before.

- `signing.DEFAULT_MAX_AGE` is now `MAX_SESSION_AGE` (6 h) rather than a flat
  4 h. **It is a ceiling, not the session length.** A signer is constructed
  before anyone has logged in, so it cannot know the role; every consumer must
  call `session_age_ok(...)` with the role from the account ROW once it has
  read it, or an admin gets six hours.

- `legal_conf.py`: every tool's backoffice cookie row publishes both numbers,
  and `last_updated` moves to 2026-08-19 fleet-wide. `notice_version` is
  deliberately unchanged — it is recorded against each participant's own
  submission as the notice they were shown, and nothing a participant is told
  has changed. Two unrelated corrections in Layoff's table, found by widening
  `closing_audit.py`'s cookie parser: `layoff_participant` published 24 hours
  where the code sets 30 minutes, `layoff_flash` 10 minutes where it sets 5.

- Bumping the minor rather than the patch: a tool that takes this pin without
  adding the second age check silently lengthens its admin sessions from four
  hours to six.

## 1.13.40 — 2026-08-18

- `.bo-account` is one column at the page's own width — the shape the Sessions,
  Classes and Users tables already use. Three cards abreast turned one account
  into a dashboard and put every field in a narrow well.

## 1.13.39 — 2026-08-17

- `.bo-account` lays the Manage account cards across the full page width, like
  every other backoffice page, instead of two columns capped at 60rem.

## 1.13.38 — 2026-08-17

- `backoffice-core.css` gains `.bo-account`: the Manage account page lays its
  cards out in two balanced columns on a desktop and one on a phone. Multi-column
  rather than grid, so a tall card beside a short one does not leave a hole under
  the short one — which is the exact shape this page has.

## 1.13.37 — 2026-08-17

- New `account.py`: e-mail-address change tokens (signed, bound to the account,
  the address they were issued from and the session epoch) plus the fleet's one
  address and display-name validator. It backs the Manage account page that now
  replaces the stand-alone change-password page in all nine tools.
- Three shared mail bodies in `emails.py`: confirm-your-new-address (to the new
  address), address-change-requested (to the old one, while the link is still
  unused) and two-factor-reset-by-an-administrator. The SMTP conversation is
  extracted to one `_smtp_send`, so the mails added since the reset mail no
  longer each carry a copy of the host/port/STARTTLS handling.
- `twofactor.is_required` now answers True for OWNER as well as ADMIN. The hub's
  own role was the one role the rule exempted; nothing depended on it yet.

## 1.13.31 — 2026-08-16

- Redact password-reset tokens and Drawbridge Prolific recruitment identifiers
  from uvicorn access records.
- Send `Referrer-Policy: no-referrer` on credential-bearing URLs so a secret
  suppressed on its own route cannot reappear as a same-origin static-asset
  referrer.
- Correct the 30 + 3×30-day public retention arithmetic for Controversy,
  Drawbridge and Moral Mirror.
- Version Drawbridge's exact retained research shape and Layoff's accurate
  pseudonymisation wording.
- Correct Drawbridge's browser-hash and erasure wording: a support message does
  not expose the participant's duplicate-prevention hash, and the hash is
  pseudonymous rather than incapable of singling out a browser session.

## 1.8.2
Legal routes answer HEAD explicitly (methods=[GET, HEAD]) — routes nested
via include_router do not get Starlette's automatic GET->HEAD, and corporate
web filters probe HEAD first.

## 1.8.1
Name every legal route (impressum, legal_notice, privacy, cookies, terms,
legal, imprint, privacy_de, cookies_de) so templates can url_path_for() them;
Phronon's base template does, and unnamed routes 500ed every page render.

## 1.8.0
Shared legal pages (phronon-legal-blueprint.md): `legal.py` (router factory +
`render_legal`), `legal_conf.py` (all nine tools' per-tool config in ONE file)
and `legal_templates/` (bilingual EN/DE partials). Route map: /impressum
(German § 5 DDG canonical), /legal-notice, /privacy, /cookies, /terms, /legal,
/imprint→301 /legal, plus /de/privacy + /de/cookies on German-UI tools.
tests/test_legal.py enforces the anti-regression register (no TMG/TTDSG/RStV/
VSBG/BFSG/ODR citations, no "5 business days", no "fully anonymous", no
"SHA-256", recipients/logging blocks byte-identical). footer.html now links
Impressum · Privacy · Cookies · Terms · Accessibility.

## 1.6.0 — 2026-07-29 (A1: two-factor login)
**New module `twofactor`** — TOTP (RFC 6238) plus single-use recovery codes,
**standard library only**. `pyotp` was the obvious choice and was rejected: the
algorithm is ~20 lines of HMAC, while a new dependency means nine checksum-lock
rebuilds and nine more things to audit. Correctness is pinned to the RFC's own
published test vectors, so it cannot silently drift from what phone apps do.

Scope is ADMIN accounts only, by the owner's decision — educators are numerous,
often first-time users on a teaching day, and a lockout mid-class is worse than
the risk it removes.

Includes ±30 s clock-drift tolerance, constant-time comparison, and recovery
codes hashed with bcrypt (passed in, so this module imports nothing external).
16 tests, six of them the RFC vectors.

## 1.5.0 — 2026-07-29 (A2: revocable sessions)
**New module `sessions`** — instantly revocable admin sessions via a
`session_epoch` integer on the account row, signed into the session cookie and
compared on every request. Revoking is one UPDATE (`session_epoch + 1`), which
invalidates every cookie already issued for that account, on every device, with
no sweep job.

Chosen over a sessions TABLE deliberately: the table costs a write per request
(or stale data), a cleanup job, and another thing that can fail during login,
and buys only per-device revocation, which nothing here has asked for. The
epoch delivers the whole of A2 — "cut off the sessions this person already
has" — for one column. Adding the table later is still possible; the epoch
remains the "revoke everything" switch alongside it.

Existing cookies carry no epoch and read as 0, which is the migration default,
so adopting this does NOT log anyone out by itself. 5 tests.

Adopted by all nine, wired at each tool's single session chokepoint, with
revocation on: password change/reset (self-service and admin-set), account
deactivation, and role change.

## 1.4.0 — 2026-07-29 (second harmonization wave)
**`rate_limit` rewritten as the superset of the five private copies.** It had
been the *smallest* of them, so adopting it as written would have weakened four
tools. Brought over first:
- **Trusted proxies** — it believed `X-Forwarded-For` from anyone, so a client
  could spoof its IP past the limit. Now honoured only behind a configured
  proxy. An EMPTY trusted list falls back to the default instead of meaning
  "trust nobody", which would have collapsed every visitor behind nginx into a
  single shared bucket (two tools' `.env` had it unset — a live latent bug).
- **Exact-match rules** — `("/backoffice", 5, 300, True)` no longer leaks the
  strict login limit onto every `/backoffice/...` page.
- `SlidingWindow` + `is_allowed(key, ...)` for in-route limits (Drawbridge,
  Whiteout), `Retry-After` on the 429, and it RETURNS rather than raises (a
  raised HTTPException in user middleware surfaces as a 500).
- The original `rules=[(prefix, max, window)]` call shape still works, so
  Layoff's existing wiring is untouched. 13 tests.

**`emails` is now the only copy of the reset e-mail.** The eight per-tool
`services/email.py` modules are 12-line wrappers supplying just TOOL_NAME and
DEFAULT_FROM; markup and SMTP handling live here.

Adopted by: all nine (rate limiting in CG/Inequality/LSR/Whiteout/Drawbridge/
Layoff; e-mail in all eight tools; security headers now including the hub).

## 1.3.0 — 2026-07-29
**New module `exports`** — `csv_safe` / `csv_safe_row`, the spreadsheet
formula-injection escaping (audit G2). One definition instead of the four
private copies the tools grew on 29 July.

Adoption wave (harmonization, TO DO D6/G7): LSR-profiler, Inequality and
Orgdesignsim replaced their private `services/csrf.py` with this package's
`csrf` module; Drawbridge's `generate_token`/`validate_token` are now thin
wrappers around `CSRFProtection`; CG/Inequality/LSR lockout went DB-backed via
`lockout`. Whiteout's CSRF stays its own (signed double-submit cookie — it
protects PRE-LOGIN participant POSTs, which the token scheme here does not
cover; recorded as deliberate).

## 1.2.1 — 2026-07-28
**Fix — the middleware ate the request body.**

Every protected POST answered 422 "Field required" with input null, including
backoffice logins, for requests carrying a perfectly valid CSRF token.

BaseHTTPMiddleware gives the route handler the same receive stream the
middleware reads from, so `await request.form()` in dispatch() drained it and
the handler saw no fields at all. Latent since the middleware was written; it
only surfaced in 1.2.0, because until the catch-all "/" exemption was refused
the middleware returned before it ever touched the body.

The raw body is now read once, the token parsed out of it, and a fresh receive
channel carrying the cached bytes put back before call_next. Multipart bodies
pass through untouched — those callers send the X-CSRF-Token header.

The 1.2.0 tests all drove a stand-in route taking no arguments, which is exactly
why they missed it. Two new tests read a real Form body and a real JSON body;
both fail against the 1.2.0 implementation. Verified on python 3.10 /
starlette 1.3.1: 20 pass with the fix, 1 fails without.

## 1.2.0 — 2026-07-28
**Security — CSRF middleware hardened; roadmap N1 (CSRF API reconciliation).**

`CSRFMiddleware` now **refuses a catch-all prefix**. `exempt_paths` entries are
matched with `path.startswith(...)`, so a bare `"/"` exempts every URL on the
site. That had shipped in two tools (LSR-profiler and ControversyGenerator),
disabling CSRF app-wide — including backoffice login, class management and user
administration — and it went unnoticed because nothing fails visibly when CSRF
is off. Passing `"/"` (or `""`) in `exempt_paths` now raises `ValueError`, which
surfaces at app boot. New in this release:

- `exempt_exact` — a set of EXACT paths, the supported way to exempt a site root
  that genuinely serves a POST (ControversyGenerator's student homepage).
- `session_cookie=None` — disables token/session binding, for tools whose cookie
  value is refreshed on every response (a bound token would never match).
- Failure **returns** a 403 instead of raising. User middleware sits outside
  Starlette's `ExceptionMiddleware`, so a raised `HTTPException` bypassed the
  app's 403 handler and surfaced as a 500. Content-negotiated: JSON when the
  caller sends `Accept: application/json`, HTML otherwise.
- `get_csrf_token(request, csrf_protection, session_cookie=None)` helper, so a
  tool's template global and its middleware cannot disagree about binding.
- First `tests/` in this repo (18 tests) — CI now runs them.

Adopted by: ControversyGenerator (replaces its deleted `services/csrf.py`).
LSR-profiler still ships its own copy, fixed in place.

## 1.1.0 — 2026-07-26
Timed session signatures. Tagged without a CHANGELOG entry or a `pyproject`
version bump — recorded here after the fact; `version` jumped 1.0.0 → 1.2.0.

## 1.0.0 — 2026-07-25
First versioned + pinned release. Repo made public; installable via
`pip install "phronon_common @ git+https://github.com/umuelle/phronon-common.git@v1.0.0"`.
Modules: kanon, joincode, signing, security_headers (per-request CSP nonce via a
`{nonce}` token in a custom `csp=`), csrf, rate_limit, lockout (5-attempt
exponential backoff), passwords, emails, provisioning (hub→tool contract).
Adopted by: Layoff, Moral Mirror (full services), + Drawbridge/Orgsim/Whiteout/
Phronon/Inequality/CG/LSR (lockout). Wider `services/` adoption tracked in the
roadmap N1 item (blocked on per-tool CSRF/rate-limit API reconciliation).

## 0.1.0
Initial extraction from Moral Mirror; imported by-path as a sibling folder.
