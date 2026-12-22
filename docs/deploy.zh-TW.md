[English](deploy.md) · **繁體中文**

[回 README](../README.zh-TW.md)

# 部署（Raspberry Pi / 任何 Debian 系列主機 + Cloudflare Tunnel）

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

## 環境設定

| 環境變數 | 預設值 | 意義 |
|---|---|---|
| `TOURPLAN_BASE_URL` | 依請求推得 | 管理員「複製連結」按鈕用的對外網址；填 `https://` 開頭的值，也會一併啟用 `Secure` cookie 與 HSTS |
| `TOURPLAN_ADMIN_PASSWORD` | — | 只在第一次啟動用：第一位管理員的密碼（至少 8 個字元）。還沒有管理員時必填 |
| `TOURPLAN_ADMIN_USER` | `admin` | 只在第一次啟動用：第一位管理員的使用者名稱 |
| `TOURPLAN_MAX_VISITORS` | `60` | 每個規劃最多幾位參與者 |

所有狀態都放在 `data/`：`tourplan.db`（SQLite）與 `secret.key`（cookie 簽章金鑰 — 弄丟的話所有人都會被登出；外流的話任何人都能偽造 session）。

## 服務的安全強化

unit 以無特權的 `tourplan` 使用者身分執行，不帶任何 capability，作業系統設為唯讀，`/root` 與 `/home` 則用空的 tmpfs 遮掉：只有程式目錄以唯讀方式掛載回來，而且只有 `data/` 可寫。所以就算程式被入侵，也讀不到共用主機上其他服務的金鑰（例如 `/root/.env`），碰不到主機的其他部分。

在主機上改過程式碼後，要再跑一次 `chmod go+rX` 那一行，服務使用者才讀得到新程式碼。

## Cloudflare Tunnel

在 `/etc/cloudflared/config.yml` 加上這段 Cloudflare Tunnel ingress 規則（要放在 catch-all 前面）：

```yaml
- hostname: plan.example.com
  service: http://localhost:8100
```

建議再加一道防護：新增一條 Cloudflare WAF 規則，只允許你所在的國家／地區存取 `/admin*`。

## 每日備份

每天半夜備份一次（SQLite 線上備份，輪替保留 7 份）：

```cron
15 4 * * * sqlite3 /root/tourplan/data/tourplan.db ".backup /root/backups/tourplan-$(date +\%a).db"
```

## 安全性

密碼用 scrypt 雜湊（stdlib），session 與訪客 token 都是 HMAC 簽章 cookie，管理員表單有 CSRF 保護，登入／加入端點也設了速率限制。程式只綁 loopback — 前面要接反向代理或 [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/)。
