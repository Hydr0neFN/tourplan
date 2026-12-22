**English** · [繁體中文](deploy.zh-TW.md)

[Back to README](../README.md)

# Deploy (Raspberry Pi / any Debian-ish box + Cloudflare Tunnel)

```bash
# on the box
sudo apt install -y python3-venv sqlite3
git clone https://github.com/Hydr0neFN/tourplan /root/tourplan
cd /root/tourplan
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt

# service user + permissions for the hardened unit (see "Hardened service" below)
sudo useradd --system --no-create-home --shell /usr/sbin/nologin tourplan
mkdir -p data && sudo chmod -R go+rX,go-w /root/tourplan
sudo chown -R tourplan:tourplan data && sudo chmod 700 data && sudo chmod -f 600 data/*

# first-start admin credentials, root-only
printf 'TOURPLAN_ADMIN_PASSWORD=%s\n' 'something-long' | sudo install -m 600 /dev/stdin /etc/tourplan.env

# systemd
sudo cp deploy/tourplan.service /etc/systemd/system/
sudo nano /etc/systemd/system/tourplan.service   # set TOURPLAN_BASE_URL + paths for your box
sudo systemctl daemon-reload && sudo systemctl enable --now tourplan
```

## Configuration

| Env var | Default | Meaning |
|---|---|---|
| `TOURPLAN_BASE_URL` | request-derived | Public base URL used by the admin "copy link" button; an `https://` value also turns on `Secure` cookies and HSTS |
| `TOURPLAN_ADMIN_PASSWORD` | — | First start only: password for the initial admin (≥ 8 chars). Required while no admin exists |
| `TOURPLAN_ADMIN_USER` | `admin` | First start only: username for the initial admin |
| `TOURPLAN_MAX_VISITORS` | `60` | Max participants per plan |

All state lives in `data/`: `tourplan.db` (SQLite) and `secret.key` (cookie-signing key — losing it logs everyone out; leaking it lets anyone forge sessions).

## Hardened service

The unit runs as the unprivileged `tourplan` user with no capabilities, a read-only OS, and `/root` + `/home` hidden behind an empty tmpfs: only the app directory is mapped back (read-only) and only `data/` is writable. An exploit in the app therefore cannot read other services' secrets on a shared box (e.g. `/root/.env`) or touch the rest of the host.

After changing the code on the box, re-run the `chmod go+rX` line so the service user can read it.

## Cloudflare Tunnel

Cloudflare Tunnel ingress (above the catch-all in `/etc/cloudflared/config.yml`):

```yaml
- hostname: plan.example.com
  service: http://localhost:8100
```

Recommended hardening: add a Cloudflare WAF rule geo-restricting `/admin*` to your country.

## Nightly backup

Nightly backup (SQLite online backup, 7 rotating copies):

```cron
15 4 * * * sqlite3 /root/tourplan/data/tourplan.db ".backup /root/backups/tourplan-$(date +\%a).db"
```

## Security

Passwords are scrypt-hashed (stdlib), sessions and visitor tokens are HMAC-signed cookies, admin forms are CSRF-protected, and login/join endpoints are rate-limited. The app binds to loopback only — put a reverse proxy or [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/) in front of it.
