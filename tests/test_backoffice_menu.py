"""The backoffice's pop-out menu and its typeface (owner, 1 January 2027).

The font comes from the tool's own address: a page that asked a font service
for it would tell that service who opened the page.
"""
import re
from pathlib import Path

import pytest
from jinja2 import DictLoader, Environment

from phronon_common import common_assets as ca
from phronon_common import shared_assets

ROOT = Path(shared_assets.MASTERS)
CSS = (ROOT / "backoffice-menu.css").read_text(encoding="utf-8")
FONTS = ca.COMPANIONS["backoffice-menu.css"]


@pytest.mark.parametrize("name", FONTS)
def test_the_font_file_is_in_the_package(name):
    path = ROOT / name
    assert path.is_file(), f"{name} is missing: the backoffice would show the system's typeface"
    assert path.read_bytes()[:4] == b"wOF2"


def test_the_fonts_licence_travels_with_it():
    text = (ROOT / "FIGTREE-LICENSE.txt").read_text(encoding="utf-8")
    assert "SIL OPEN FONT LICENSE" in text.upper()


def test_the_sheet_asks_only_its_own_folder_for_the_font():
    used = re.findall(r"url\(\s*[\"']?([^\"')]+)", CSS.split("@font-face", 1)[1].split("/* ", 1)[0])
    assert set(used) == set(FONTS)


def test_no_shared_sheet_or_script_loads_from_another_site():
    for name in shared_assets.ASSETS:
        text = (ROOT / name).read_text(encoding="utf-8")
        assert not re.search(r"url\(\s*[\"']?(https?:)?//|@import[^;]*//|fonts\.(googleapis|gstatic)", text), name


def test_the_font_is_served_where_the_sheet_looks_for_it(tmp_path, monkeypatch):
    from fastapi import FastAPI
    from fastapi.templating import Jinja2Templates
    from fastapi.testclient import TestClient

    masters = tmp_path / "masters"
    masters.mkdir()
    for name in ("pyproject.toml", "backoffice-menu.css", "passkeys.js"):
        (masters / name).write_bytes((ROOT / name).read_bytes())
    for name in FONTS:
        (masters / name).write_bytes(b"wOF2 a stand-in")
    monkeypatch.setattr(shared_assets, "MASTERS", masters)
    templates = Jinja2Templates(directory=str(tmp_path))
    templates.env.globals["asset"] = lambda p: p

    def client(listed):
        app = FastAPI()
        kit = ca.install(app, templates, listed)
        return kit.release, TestClient(app, base_url="https://testserver")

    release, c = client(["backoffice-menu.css"])
    for name in FONTS:
        r = c.get(f"/common/{release}/{name}")
        assert r.status_code == 200 and r.headers["content-type"] == "font/woff2"
    release, c = client(["passkeys.js"])
    assert c.get(f"/common/{release}/{FONTS[0]}").status_code == 404


def _menu(call):
    env = Environment(autoescape=True, loader=DictLoader({
        "menu.html": (ROOT / "account_templates" / "menu.html").read_text(encoding="utf-8"),
        "page.html": '{% import "menu.html" as menu %}{{ ' + call + " }}"}))
    return env.get_template("page.html").render()


def test_the_subpages_are_the_ones_the_tool_has():
    html = _menu('menu.material(["overview", "run"])')
    assert re.findall(r'href="([^"]+)"', html) == [
        "/backoffice/materials?tab=overview", "/backoffice/materials?tab=run"]
    assert re.findall(r'href="([^"]+)"', _menu("menu.sessions()")) == [
        "/backoffice/sessions/new", "/backoffice/dashboard?archived=1"]
    assert "archived" not in _menu("menu.sessions(archive=False)")
    assert "sessions/new" not in _menu("menu.sessions(new=False)")


def test_filters_are_as_high_as_the_search_box():
    """Found by the browser journeys on 1 January 2027: only the search box had grown."""
    assert re.search(r"\.table-controls :is\(input\.table-search, select\) \{[^}]*\bheight: 42px", CSS)


def test_todays_card_is_the_dashboards_alone():
    script = (ROOT / "backoffice-menu.js").read_text(encoding="utf-8")
    assert re.search(r"function today\(\) \{\s*if \(!/.*dashboard.*location\.pathname\)\) return;", script)
