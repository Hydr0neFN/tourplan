**English** · [繁體中文](README.zh-TW.md)

# 揪日子 tourplan

A tiny self-hosted date-picking app for group trips. You run it on your own machine for your family and friends, including the least tech-savvy members.

<img width="503" height="861" alt="image" src="https://github.com/user-attachments/assets/d457e1fe-2d1f-4dbe-b010-eb2190a90c7d" />

<img width="867" height="866" alt="image" src="https://github.com/user-attachments/assets/b54eff93-ca3a-41a1-b8a5-8751dbc59c90" />

## At a glance

| | |
|---|---|
| **What I built** | Self-hosted web app for picking trip dates, made for phones and elderly users: the host opens a plan and sets a date range, family and friends open the link and tap dates to say OK / not OK, and the host sees at a glance which day most people can make. |
| **Problem** | Like Doodle / When2meet, but with reversed defaults: every day starts as available and you tap to deny. Votes are binary, emoji avatars replace accounts, and the flow is simple enough for grandparents. |
| **Stack** | FastAPI · SQLite (WAL) · Jinja2 · vanilla JS. No build step, no Node, no accounts database. One `pip install`, ~50 MB RAM. Runs happily on a Raspberry Pi. |
| **Status** | Active |

## How it works

```
   host                                  visitor (phone)
    |  /admin  -> create plan              |
    |  share link /t/<slug>  ---------->   |  open link, optional name
    |                                      |  every day starts 可以 (green)
    |                                      |  tap -> 不行 (red), tap again -> back
    |  results table: emoji row per day <--|
    |  (who can attend; who can't is in the participant list)
```

Joining a plan means "all days OK", and only denials are stored. The common case (most people free most days) is zero rows.

Each day cell shows who can attend as a tiny emoji row (`🐸+2` overflow). Who can't attend is kept out of the cells (mixed rows confused elderly testers) and lives in the participant list instead. Each plan gets an unguessable link (`/t/<slug>`); the host runs as many plans as needed.

Feature details:

- **Tap to toggle** — every plannable day starts green (可以). Tap it once → red (不行). Tap again → back. No forms, no drag-select, nothing to get lost in.
- **No visitor accounts** — visitors optionally enter a name (or skip). Identity is a signed cookie; returning visitors keep their votes. Nameless visitors get an emoji nickname from a 24-icon pool (小花 🌸, 小蛙 🐸, …).
- **Per-person summary** — participant list shows each person's "not OK" dates as compressed ranges (`8/11、14–15`); tap to expand full detail. Designed so a mis-tap never changes state — elderly-safe.
- **Multi-month calendars** — range can span months; they stack vertically (2-up on desktop).
- **Voting deadline (截止收單)** — optional per-plan cutoff date (Taiwan time, inclusive); voting locks automatically, plus a manual close/reopen toggle.
- **Anonymity switch** — per-plan: show real names, or show everyone as emoji nicknames (host results always show real names).
- **Multi-host** — multiple admin accounts on one instance; each host sees and manages only their own plans. Hosts can remove a participant (and their votes) straight from the results table — handy for phantom identities created by incognito windows or cleared cookies.
- **First-visit tutorial** — 3-step overlay, replayable via the `?` button.
- **Bilingual** — 繁體中文（台灣）default, English toggle, per-user cookie.
- **Near-realtime** — 5-second polling + instant refresh when the tab regains focus; all responses `Cache-Control: no-store` so mobile browsers never show stale votes.

## Design notes

- **No highlight mode** — tapping a participant never restyles the calendar (an earlier design did; it confused elderly testers when mis-tapped). Availability detail renders as plain text ranges instead.
- **Timezone** — deadlines evaluate against UTC+8 (Taiwan) regardless of server timezone.

## Security

Passwords are scrypt-hashed (stdlib), sessions and visitor tokens are HMAC-signed cookies, admin forms are CSRF-protected, and login/join endpoints are rate-limited. The app binds to loopback only — put a reverse proxy or [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/) in front of it.

## Build / run

```bash
git clone https://github.com/<you>/tourplan && cd tourplan
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt          # Windows: .venv\Scripts\pip
.venv/bin/python -m uvicorn app.main:app --port 8100   # first start: see below
```

There is no default login. On the first start (no admin exists yet) the app refuses to start unless `TOURPLAN_ADMIN_PASSWORD` (≥ 8 chars; optionally `TOURPLAN_ADMIN_USER`, default `admin`) is set, and creates that admin from it:

```bash
TOURPLAN_ADMIN_PASSWORD='something-long' .venv/bin/python -m uvicorn app.main:app --port 8100
```

Open `http://127.0.0.1:8100/admin`, log in, create a plan, copy its link, share it. Later starts ignore the variable once an admin exists — drop it.

## Configuration

| Env var | Default | Meaning |
|---|---|---|
| `TOURPLAN_BASE_URL` | request-derived | Public base URL used by the admin "copy link" button; an `https://` value also turns on `Secure` cookies and HSTS |
| `TOURPLAN_ADMIN_PASSWORD` | — | First start only: password for the initial admin (≥ 8 chars). Required while no admin exists |
| `TOURPLAN_ADMIN_USER` | `admin` | First start only: username for the initial admin |
| `TOURPLAN_MAX_VISITORS` | `60` | Max participants per plan |

All state lives in `data/`: `tourplan.db` (SQLite) and `secret.key` (cookie-signing key — losing it logs everyone out; leaking it lets anyone forge sessions).

## Deploy

Full steps — Raspberry Pi / Debian box, the hardened systemd unit, Cloudflare Tunnel ingress and the nightly backup — are in [docs/deploy.md](docs/deploy.md).

In short: install with the Quickstart steps on the box, put the unit from [`deploy/tourplan.service`](deploy/tourplan.service) under `/etc/systemd/system/`, and put Cloudflare Tunnel in front of the loopback port. The unit runs the app as an unprivileged user with a read-only OS, so an exploit in the app cannot reach the rest of the host.

## Repo layout

```
app/             FastAPI app (main.py, auth.py, db.py, i18n.py, icons.py)
app/static/      app.css, tour.js
app/templates/   Jinja2 pages (admin + visitor)
deploy/          tourplan.service
```

## Limits and open items

These are design limits and open items. None of them is a measured result:

- **Loopback bind** — the app has no TLS of its own. A reverse proxy or Cloudflare Tunnel must sit in front of it.
- **Deadlines are fixed to UTC+8 (Taiwan)** — the server timezone does not matter, but no other timezone can be used.
- **Scale is not measured** — the only figures are ~50 MB RAM and "runs happily on a Raspberry Pi".

## License

MIT — see [LICENSE](LICENSE).
