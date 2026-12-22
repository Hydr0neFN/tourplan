"""Server-side tests for tourplan UX/reliability fixes (no live service required)."""
import json
import re
import secrets

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def app_ctx(tmp_path, monkeypatch):
    monkeypatch.setenv("TOURPLAN_ADMIN_USER", "admin")
    monkeypatch.setenv("TOURPLAN_ADMIN_PASSWORD", "testpass123")
    monkeypatch.delenv("TOURPLAN_BASE_URL", raising=False)

    from app import db

    monkeypatch.setattr(db, "DATA_DIR", tmp_path)
    monkeypatch.setattr(db, "DB_PATH", tmp_path / "tourplan.db")

    from app import auth, main

    monkeypatch.setattr(auth.signer, "key", b"test-secret-key-0123456789abcdef")
    auth.login_throttle.hits.clear()
    auth.join_throttle.hits.clear()
    db.init()
    with TestClient(main.app) as client:
        yield client, db


def _seed_tour(db, slug="demo", title="Family Trip", start="2026-12-04", end="2026-12-08"):
    con = db.connect()
    try:
        owner = con.execute("SELECT MIN(id) id FROM admins").fetchone()["id"]
        cur = con.execute(
            "INSERT INTO tours(slug, title, description, date_start, date_end, owner_id)"
            " VALUES(?,?,?,?,?,?)",
            (slug, title, "Test plan", start, end, owner),
        )
        con.commit()
        return cur.lastrowid
    finally:
        con.close()


def _seed_visitor(db, tour_id, name, icon_idx, denies=()):
    con = db.connect()
    try:
        cur = con.execute(
            "INSERT INTO visitors(tour_id, name, icon_idx, token) VALUES(?,?,?,?)",
            (tour_id, name, icon_idx, secrets.token_urlsafe(16)),
        )
        vid = cur.lastrowid
        for day in denies:
            con.execute("INSERT INTO denies(visitor_id, date) VALUES(?,?)", (vid, day))
        con.commit()
        return vid
    finally:
        con.close()


def _bootstrap_state(html: str) -> dict:
    m = re.search(
        r'<script id="bootstrap" type="application/json">(.*?)</script>', html, re.DOTALL
    )
    assert m, "bootstrap JSON missing"
    return json.loads(m.group(1))


def test_og_tags_on_tour_page(app_ctx):
    client, db = app_ctx
    _seed_tour(db, slug="demo", title="Hualien Trip", start="2026-12-04", end="2026-12-08")

    resp = client.get("/t/demo")
    assert resp.status_code == 200
    body = resp.text
    assert '<meta property="og:type" content="website">' in body
    assert '<meta property="og:title" content="Hualien Trip">' in body
    assert '<meta property="og:description" content="2026-12-04 – 2026-12-08">' in body


def test_tutorial_text_has_no_red_row(app_ctx):
    client, db = app_ctx
    from app.i18n import STRINGS

    for lang, table in STRINGS.items():
        for key, val in table.items():
            text = " ".join(val) if isinstance(val, list) else str(val)
            assert "紅排" not in text, f"{lang}.{key} still mentions 紅排"
            assert "red row" not in text.lower(), f"{lang}.{key} still mentions red row"
        assert "save_error" in table
        assert "best_dates_fmt" in table

    _seed_tour(db, slug="demo")
    for lang in ("zh", "en"):
        resp = client.get(f"/t/demo?lang={lang}")
        assert resp.status_code == 200
        assert "紅排" not in resp.text
        assert "red row" not in resp.text.lower()


def test_best_dates_hidden_below_two_participants(app_ctx):
    client, db = app_ctx
    tour_id = _seed_tour(db, slug="demo", start="2026-12-04", end="2026-12-06")

    assert client.get("/t/demo/api/state").json()["best"] is None

    _seed_visitor(db, tour_id, "Alice", 0, denies=["2026-12-04"])
    state = client.get("/t/demo/api/state").json()
    assert state["best"] is None

    html = client.get("/t/demo").text
    assert _bootstrap_state(html)["best"] is None
    assert 'id="best-line"' in html


def test_best_dates_with_three_voters(app_ctx):
    client, db = app_ctx
    tour_id = _seed_tour(db, slug="demo", start="2026-12-04", end="2026-12-08")

    # 12/04: 2 ok (Bob, Carol)
    # 12/05: 3 ok (all)
    # 12/06: 3 ok (all)
    # 12/07: 1 ok (Alice)
    # 12/08: 2 ok (Alice, Bob)
    _seed_visitor(db, tour_id, "Alice", 0, denies=["2026-12-04"])
    _seed_visitor(db, tour_id, "Bob", 1, denies=["2026-12-07"])
    _seed_visitor(db, tour_id, "Carol", 2, denies=["2026-12-07", "2026-12-08"])

    state = client.get("/t/demo/api/state").json()
    assert state["best"] == {
        "dates": ["2026-12-05", "2026-12-06"],
        "count": 3,
        "total": 3,
    }
    assert _bootstrap_state(client.get("/t/demo").text)["best"] == state["best"]


def test_best_dates_ties_and_all_denied(app_ctx):
    client, db = app_ctx
    tour_id = _seed_tour(db, slug="tie", start="2026-12-04", end="2026-12-07")
    # 12/04: 1 ok, 12/05: 2 ok, 12/06: 1 ok, 12/07: 2 ok
    _seed_visitor(db, tour_id, "A", 0, denies=["2026-12-04", "2026-12-06"])
    _seed_visitor(db, tour_id, "B", 1, denies=["2026-12-04", "2026-12-06"])
    _seed_visitor(db, tour_id, "C", 2, denies=["2026-12-05", "2026-12-07"])

    state = client.get("/t/tie/api/state").json()
    assert state["best"] == {
        "dates": ["2026-12-05", "2026-12-07"],
        "count": 2,
        "total": 3,
    }

    none_id = _seed_tour(db, slug="none", start="2026-12-04", end="2026-12-05")
    _seed_visitor(db, none_id, "A", 0, denies=["2026-12-04", "2026-12-05"])
    _seed_visitor(db, none_id, "B", 1, denies=["2026-12-04", "2026-12-05"])
    assert client.get("/t/none/api/state").json()["best"] is None


def test_admin_links_include_open_external_browser(app_ctx):
    client, db = app_ctx
    tour_id = _seed_tour(db, slug="demo")

    login = client.post(
        "/admin/login",
        data={"username": "admin", "password": "testpass123"},
        follow_redirects=False,
    )
    assert login.status_code == 303

    tours_html = client.get("/admin").text
    assert '/t/demo?openExternalBrowser=1"' in tours_html

    detail_html = client.get(f"/admin/tours/{tour_id}").text
    assert 'data-link="' in detail_html
    assert detail_html.count("/t/demo?openExternalBrowser=1") >= 2
