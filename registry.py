"""One place that says what a tool IS: the canonical fleet registry.

WHY THIS EXISTS
A tool is identified by at least six different strings, and code kept picking
whichever was nearest to hand:

  fleet key            `polarity`               server-ops/fleet.conf, legal_conf
  workspace directory  `polarity-profiler`      the Mac, server-ops gates
  GitHub repository    `polarity-profiler`      CI checks out under THIS name
  systemd unit / path  `polarity-profiler`      /var/www/polarity-profiler
  entitlement key      `polarity_profiler`      the hub, PROVISION_SECRET_<KEY>
  display name         `Polarity Profiler`      notices, e-mail, page titles

On 4 September 2026 a fleet test derived a tool's identity from its checkout
directory and turned CI red on every repository, because GitHub checks
`ControversyGenerator` out as `controversy-generator`. The same week the hub
was found linking Polarity Profiler at its LEGACY domain in `app.py` while its
own `fleet_client.py` used the canonical one — the hub disagreeing with itself,
in two files, about one tool.

WHAT IS HERE, AND WHAT IS NOT
`ToolIdentity` holds the stable operational facts, owned centrally. It does NOT
own deployment mechanics: `fleet.conf` stays the map deploy.sh reads, and
`server-ops/tool_registry_check.py` compares the two so they cannot disagree in
silence.

`ToolPresentation` — the tagline, the description, who it is for, how long it
takes — is deliberately a separate object. It is marketing copy that changes on
its own schedule, and nothing operational should ever read it.

Standard library only: this is imported by tools, by the hub, by ops scripts
and by tests.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass


# ── Entry addresses (3 October 2026, owner's decision) ──────────────────────
# Until then the eight teaching tools disagreed: Controversy Generator and
# Polarity Profiler signed in at /backoffice (and 404ed /backoffice/login),
# Drawbridge and Moral Mirror listed sessions at /backoffice/ and /backoffice
# (and 404ed /backoffice/dashboard), Inequality and OrgDesignSim 404ed
# /backoffice. Now one shape: sign in at BACKOFFICE_LOGIN, land on
# BACKOFFICE_DASHBOARD, and /backoffice or /backoffice/ lead to one or the
# other depending on whether you are signed in. The old addresses redirect.
# The hub kept /admin until it moved onto the account kit (PH-007, 19 November
# 2026); since then all ten answer these, and the hub forwards its old /admin
# addresses. Read these here; never spell them out again in a script.
BACKOFFICE_LOGIN = "/backoffice/login"
BACKOFFICE_DASHBOARD = "/backoffice/dashboard"

#: The kinds of project the fleet runs (ToolIdentity.kind).
KINDS = ("teaching", "hub", "content")


@dataclass(frozen=True)
class ToolIdentity:
    """The stable facts. Every field is a name something else already uses."""

    key: str                      #: fleet key — fleet.conf column 1, legal_conf key
    repo_dir: str                 #: the workspace directory on the Mac
    github_repo: str              #: the GitHub repository; CI checks out under this
    service: str                  #: systemd unit, and the leaf of the server path
    server_path: str              #: where the deploy puts it
    port: int                     #: the localhost port its service listens on
    entitlement_key: str          #: the hub's key, and PROVISION_SECRET_<KEY>
    display_name: str             #: the brand, as it reaches a person
    canonical_domain: str         #: the one address that serves the tool
    locales: tuple[str, ...]      #: the languages its legal notices are published in (README §4)
    legacy_domains: tuple[str, ...] = ()   #: 301 to canonical_domain, never served
    short_name: str = ""          #: where a card needs fewer words; defaults to display_name
    #: The languages its participant pages speak, one per i18n/<lang>.json;
    #: defaults to `locales`. Layoff and Moral Mirror speak ten, while their
    #: notices are in one or two (owner, 13 November 2026, FL-135 decision 23).
    participant_locales: tuple[str, ...] = ()
    #: What the project is (owner, 1 December 2026), one of KINDS: "teaching",
    #: a tool educators run sessions with for participants; "hub", the suite's
    #: own site; "content", a site of pages, posts and a newsletter with a
    #: backoffice for its authors and no sessions or participants. The
    #: classroom gates read TEACHING_TOOLS, which is derived from it.
    kind: str = "teaching"
    #: The host name that serves the project while its canonical domain still
    #: points elsewhere (a site being moved; owner, 1 December 2026): a name
    #: under the canonical domain, served alone and kept out of search engines.
    #: Empty for a project that is live at its domain. `live_domain` is where
    #: the project answers today; mail, notices and printed addresses keep the
    #: canonical domain.
    staged_at: str = ""
    #: Whether the project is part of the Phronon suite. A project outside it
    #: (Decision Room, owner, 17 December 2026) uses the commons but is not on
    #: the hub, and its pages, mails and machine-readable files do not name the
    #: suite.
    in_suite: bool = True

    def __post_init__(self) -> None:
        if self.kind not in KINDS:
            raise ValueError(f"{self.key}: kind {self.kind!r} is not one of {KINDS}")
        if self.staged_at and not (self.staged_at.endswith("." + self.canonical_domain)
                                   and self.staged_at == self.staged_at.lower()
                                   and not self.staged_at.startswith("www.")):
            raise ValueError(f"{self.key}: staged_at {self.staged_at!r} is not a name under "
                             f"{self.canonical_domain}")
        if not self.short_name:
            object.__setattr__(self, "short_name", self.display_name)
        if not self.participant_locales:
            object.__setattr__(self, "participant_locales", self.locales)

    @property
    def public_url(self) -> str:
        return f"https://{self.canonical_domain}"

    @property
    def live_domain(self) -> str:
        """Where the project answers today: its staging name while it has one."""
        return self.staged_at or self.canonical_domain

    @property
    def live_url(self) -> str:
        return f"https://{self.live_domain}"

    @property
    def login_path(self) -> str:
        """Where an account holder signs in: one address fleet-wide since
        3 October 2026, the hub's too since 19 November 2026 (BACKOFFICE_LOGIN)."""
        return BACKOFFICE_LOGIN

    @property
    def dashboard_path(self) -> str:
        """Where a signed-in account holder lands: the sessions list."""
        return BACKOFFICE_DASHBOARD

    @property
    def default_sender(self) -> str:
        """The From: address, unless the environment overrides it.

        Derived rather than stored: every tool in the fleet sends as info@ its
        own canonical domain, and a stored copy would be one more string to
        disagree with the domain beside it.
        """
        return f"info@{self.canonical_domain}"

    @property
    def all_domains(self) -> tuple[str, ...]:
        return (self.canonical_domain,) + self.legacy_domains


@dataclass(frozen=True)
class ToolPresentation:
    """What a tool says about itself. Copy, not configuration.

    Deliberately separate from ToolIdentity: this is prose that changes on its
    own schedule, and nothing operational should read it. It reached the world
    from a `_TOOL` dict written out in each of the eight applications, feeding
    /about, /llms.txt and the schema.org graph — with the hub keeping a tenth
    copy of four of the fields for its cards. Two keys in that dict, `name` and
    `url`, were never presentation at all; they are identity, and they are not
    repeated here.

    The hub calls the tagline a "lede". Same sentence, one field.
    """

    key: str
    tagline: str
    blurb: str
    audience: str
    duration: str               #: one value per tool: the hub's chip AND /about
    how: tuple[str, ...]        #: the numbered steps of a session


#: Every tool, keyed by fleet key. The hub is in here too: it is deployed,
#: monitored and gated like the rest, and leaving it out is how a fleet-wide
#: rule quietly stops covering nine.
TOOLS: dict[str, ToolIdentity] = {
    t.key: t for t in (
        ToolIdentity(
            key="controversy", repo_dir="ControversyGenerator",
            github_repo="controversy-generator", service="controversygenerator",
            server_path="/var/www/controversygenerator", port=8001,
            entitlement_key="controversy_generator",
            display_name="Controversy Generator",
            canonical_domain="controversygenerator.org", locales=("en",),
        ),
        ToolIdentity(
            key="drawbridge", repo_dir="Drawbridge-Drama",
            github_repo="drawbridge-drama", service="drawbridge-drama",
            server_path="/var/www/drawbridge-drama", port=8004,
            entitlement_key="drawbridge_drama", display_name="Drawbridge Drama",
            canonical_domain="drawbridge-drama.org", locales=("en",),
        ),
        ToolIdentity(
            key="inequality", repo_dir="Inequality",
            github_repo="inequality", service="inequality-explorer",
            server_path="/var/www/inequality-explorer", port=8005,
            entitlement_key="inequality_explorer",
            display_name="Inequality Explorer",
            canonical_domain="inequality-explorer.org", locales=("en",),
        ),
        ToolIdentity(
            key="layoff", repo_dir="Layoff-Exercise",
            github_repo="layoff-exercise", service="layoff-exercise",
            server_path="/var/www/layoff-exercise", port=8000,
            entitlement_key="layoff_exercise", display_name="Layoff Exercise",
            canonical_domain="layoff-exercise.org", locales=("en", "de"),
            participant_locales=("ar", "de", "en", "es", "fr", "hi", "it", "pt", "ru", "zh"),
        ),
        ToolIdentity(
            key="polarity", repo_dir="polarity-profiler",
            github_repo="polarity-profiler", service="polarity-profiler",
            server_path="/var/www/polarity-profiler", port=8003,
            entitlement_key="polarity_profiler", display_name="Polarity Profiler",
            canonical_domain="polarity-profiler.org",
            # No legacy domain since 3 October 2026: lsr-profiler.org was  (old-name-ok)
            # retired with its redirect (no QR posters in use any more; owner,
            # TO DO PP-004).
            locales=("en", "de"),
        ),
        ToolIdentity(
            key="moralmirror", repo_dir="Moral-mirror",
            github_repo="moral-mirror", service="moral-mirror",
            server_path="/var/www/moral-mirror", port=8010,
            entitlement_key="moral_mirror", display_name="Moral Mirror",
            canonical_domain="moral-mirror.org", locales=("en",),
            participant_locales=("ar", "de", "en", "es", "fr", "hi", "it", "pt", "ru", "zh"),
        ),
        ToolIdentity(
            key="orgsim", repo_dir="Orgdesignsim",
            github_repo="orgdesignsim", service="orgdesignsim",
            server_path="/var/www/orgdesignsim", port=8002,
            entitlement_key="orgdesignsim", display_name="OrgDesignSim",
            canonical_domain="orgdesignsim.org", locales=("en",),
        ),
        ToolIdentity(
            key="whiteout", repo_dir="Whiteout",
            github_repo="whiteout", service="whiteout-exercise",
            server_path="/var/www/whiteout-exercise", port=8006,
            entitlement_key="whiteout", display_name="Whiteout Exercise",
            # The hub's card has said just "Whiteout" since it was written;
            # the notice, the e-mail and the page titles say "Whiteout
            # Exercise". Both are deliberate, which is why there are two fields
            # rather than one argument about which is right.
            short_name="Whiteout",
            canonical_domain="whiteout-exercise.org", locales=("en", "de"),
        ),
        ToolIdentity(
            key="peakseason", repo_dir="Peak-Season",
            github_repo="peak-season", service="peak-season",
            server_path="/var/www/peak-season", port=8011,
            entitlement_key="peak_season", display_name="Peak Season",
            canonical_domain="peak-season.org", locales=("en",),
            participant_locales=("ar", "de", "en", "es", "fr", "hi", "it", "pt", "ru", "zh"),
        ),
        ToolIdentity(
            key="caseguide", repo_dir="Ultimate-Case-Guide",
            github_repo="ultimate-case-guide", service="ultimatecaseguide",
            server_path="/var/www/ultimatecaseguide", port=8012,
            entitlement_key="ultimatecaseguide", display_name="The Ultimate Case Guide",
            canonical_domain="ultimatecaseguide.org", locales=("en",),
            # The companion site of a book (owner, 1 December 2026): pages, a
            # blog and a newsletter. It has no sessions and no participants,
            # and nothing a visitor or subscriber sees names the suite.
            kind="content",
            # Live at its domain since the owner's switch of 1 December 2026.
            # It was staged at new.ultimatecaseguide.org before (`staged_at`).
        ),
        ToolIdentity(
            key="decision", repo_dir="Decision-Room",
            github_repo="decision-room", service="decision-room",
            server_path="/var/www/decision-room", port=8013,
            entitlement_key="decision_room", display_name="Decision Room",
            canonical_domain="decision-room.org", locales=("en", "de"),
            staged_at="new.decision-room.org", in_suite=False,
        ),
        ToolIdentity(
            key="phronon", repo_dir="Phronon",
            github_repo="phronon", service="phronon",
            server_path="/var/www/phronon", port=8007,
            entitlement_key="phronon", display_name="Phronon",
            canonical_domain="phronon.org", locales=("en",), kind="hub",
        ),
    )
}

#: The teaching tools: every project of kind "teaching", so neither the hub
#: nor a content site. The distinction is load-bearing in a dozen places
#: (participant flows, share cards, the fleet brand list), and each of them
#: used to spell it out for itself. Derived from `kind` since 1 December 2026;
#: until then it was "everything except the hub".
TEACHING_TOOLS: tuple[str, ...] = tuple(k for k, t in TOOLS.items() if t.kind == "teaching")
#: The teaching tools on the hub, in its catalogue and its fleet overview.
SUITE_TOOLS: tuple[str, ...] = tuple(k for k in TEACHING_TOOLS if TOOLS[k].in_suite)


def by_repo_dir(name: str) -> ToolIdentity:
    for t in TOOLS.values():
        if t.repo_dir == name:
            return t
    raise KeyError(f"no tool has repository directory {name!r}")


def by_github_repo(name: str) -> ToolIdentity:
    for t in TOOLS.values():
        if t.github_repo == name:
            return t
    raise KeyError(f"no tool has GitHub repository {name!r}")


def by_entitlement(key: str) -> ToolIdentity:
    for t in TOOLS.values():
        if t.entitlement_key == key:
            return t
    raise KeyError(f"no tool has entitlement key {key!r}")


def by_domain(domain: str) -> ToolIdentity:
    """Canonical or legacy — whichever address arrived."""
    d = domain.lower().removeprefix("www.")
    for t in TOOLS.values():
        if d in t.all_domains:
            return t
    raise KeyError(f"no tool serves {domain!r}")


def display_names() -> tuple[str, ...]:
    """Every brand in the fleet but the hub's own.

    This is the list the e-mail leak check uses: a message for one project must
    carry its own name and no other. It lived as eight private copies, five of
    which had dropped a name; `phronon_common.mail_diagnostics` holds the
    canonical tuple and now derives it from here. The hub is left out because
    the fleet's mails close with its name; a content site is in (since
    1 December 2026), so its name in another tool's mail is found too.
    """
    return tuple(t.display_name for t in TOOLS.values() if t.kind != "hub")


#: The file each teaching tool keeps its presentation in, beside app.py (TO DO
#: FL-134, 13 November 2026): its tagline, blurb, audience, duration and steps,
#: which `phronon_common.machine_facing` turns into /about, /llms.txt and the
#: JSON-LD. The hub keeps a checked copy of each in
#: Phronon/fleet_presentations/<key>.json (server-ops/fleet_files.py); it has
#: no file of its own, since its About page describes the suite.
PRESENTATION_FILE = "presentation.json"
_PRESENTATION_FIELDS = ("key", "tagline", "blurb", "audience", "duration", "how")


def presentation_from_file(path: str | os.PathLike[str], key: str) -> ToolPresentation:
    """A tool's presentation from its own JSON file.

    The text used to live in a shared table here, so a wording change for one
    tool was a shared release that restarted all ten services. Now it is that
    tool's file: its own deploy ships it. The file names its key, and it must
    be the key the tool passes; every field is present and non-empty, `how`
    a list of sentences.
    """
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, dict) or sorted(data) != sorted(_PRESENTATION_FIELDS):
        raise ValueError(f"{path}: needs exactly the fields {', '.join(_PRESENTATION_FIELDS)}")
    if data["key"] != key:
        raise ValueError(f"{path}: written for {data['key']!r}, read for {key!r}")
    how = data["how"]
    if not (isinstance(how, list) and how and all(isinstance(x, str) and x for x in how)):
        raise ValueError(f"{path}: 'how' must be a list of non-empty sentences")
    for name in ("tagline", "blurb", "audience", "duration"):
        if not (isinstance(data[name], str) and data[name].strip()):
            raise ValueError(f"{path}: {name!r} must be a non-empty string")
    return ToolPresentation(key=key, tagline=data["tagline"], blurb=data["blurb"],
                            audience=data["audience"], duration=data["duration"], how=tuple(how))

