**English** · [繁體中文](README.zh-TW.md)

# 揪日子 tourplan

Picking a day for a family outing is easy until half the family will not make an account. tourplan is a small self-hosted page where **every day starts as "I can"** and you tap only the days you can't. One link, no sign-up, and it was built for the least tech-savvy person in the group.

<p><img src="docs/img/visitor-en.png" width="360" alt="Phone view of a plan: three weeks of green days, three tapped red, and under the calendar a list of who cannot make which dates"></p>

The screenshots use invented demo data. Green or red is your own answer. The little emoji and `+3` say how many others can make it.

## Why everything starts green

Doodle and When2meet ask you to mark the days that work. Most relatives are free most days, so here the question is turned around: joining means "all days are fine", and the database stores only the "no"s. Someone who is always free costs zero rows and, better, zero taps.

Two more choices came from watching elderly testers get lost:

- A day cell lists only the people who **can** come. Mixing yes and no icons in one cell confused them.
- Tapping a name unfolds that person's dates as plain text (`3/9–10、16`). An earlier version highlighted the calendar instead, and a mis-tap looked like the answers had changed.

## What the host sees

<p><img src="docs/img/results-en.png" width="720" alt="Host view: one row per day and one column per person with ticks and crosses; the five days that all six people can make are highlighted blue"></p>

One row per day, one column per person, a count on the right. The best days are highlighted, here five days where all 6 of 6 can come. The × above a name removes that person and their votes, which is how you get rid of the ghosts left by incognito windows and cleared cookies.

Each plan has its own unguessable link and a few switches:

- **Deadline**: optional, inclusive, Taiwan time. There is also a manual close and reopen.
- **Anonymous**: visitors see emoji nicknames (小花 🌸, 小蛙 🐸, from a pool of 24). The host still sees real names.
- **Name**: optional by default, or required.

Several hosts can share one install, and each sees only their own plans. Visitors get a three-step tutorial the first time, the UI is 繁體中文 by default with an English toggle, and a signed cookie keeps their answers when they come back.

## Run it

```bash
git clone https://github.com/Hydr0neFN/tourplan && cd tourplan
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt          # Windows: .venv\Scripts\pip
TOURPLAN_ADMIN_PASSWORD='something-long' .venv/bin/python -m uvicorn app.main:app --port 8100
```

Then open `http://127.0.0.1:8100/admin`, create a plan and send the link.

There is no default login. While no admin exists, the app refuses to start without `TOURPLAN_ADMIN_PASSWORD` (8 characters or more). Once one exists the variable is ignored, so drop it.

| Env var | Default | Meaning |
|---|---|---|
| `TOURPLAN_ADMIN_PASSWORD` | none | First start only: password of the first admin |
| `TOURPLAN_ADMIN_USER` | `admin` | First start only: its user name |
| `TOURPLAN_BASE_URL` | from the request | Public URL for the "copy link" button. An `https://` value also turns on `Secure` cookies and HSTS |
| `TOURPLAN_MAX_VISITORS` | `60` | Participants per plan |

All state is in `data/`: `tourplan.db` (SQLite) and `secret.key`, the cookie-signing key. Losing the key logs everyone out; leaking it lets anyone forge a session.

## Putting it online

The app has no TLS of its own and listens on `127.0.0.1` unless you tell it otherwise. It also trusts the client-IP headers from whatever sits in front, so keep a reverse proxy or [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/) there and do not expose the port directly.

[docs/deploy.md](docs/deploy.md) has the Raspberry Pi steps, the sandboxed [systemd unit](deploy/tourplan.service) (unprivileged user, read-only OS, only `data/` writable), the tunnel config and a nightly backup.

## Tests

`pip install -r requirements-dev.txt`, then `python -m pytest -q`. They need no running server.

## Under the hood

FastAPI, SQLite in WAL mode, Jinja2 and vanilla JS, with no build step. Phones poll every 5 seconds and again when the tab comes back to the front; pages and API answers are sent `no-store` so nobody reads stale votes. Passwords are scrypt-hashed, cookies HMAC-signed, admin forms CSRF-protected, and login and join are rate-limited per IP. It takes about 50 MB of RAM and runs happily on a Raspberry Pi.

Deadlines are fixed to UTC+8 whatever the server's timezone says. How far it scales has not been measured.

## License

MIT, see [LICENSE](LICENSE).
