[English](README.md) · **繁體中文**

# 揪日子 tourplan

一個超輕量的自架「揪團選日子」網頁 app。自己開在機器上，給家人朋友用，連最不熟悉科技的長輩也能上手。

<img width="503" height="861" alt="image" src="https://github.com/user-attachments/assets/d457e1fe-2d1f-4dbe-b010-eb2190a90c7d" />

<img width="867" height="866" alt="image" src="https://github.com/user-attachments/assets/b54eff93-ca3a-41a1-b8a5-8751dbc59c90" />

## 一眼看懂

| | |
|---|---|
| **做了什麼** | 自架的出遊選日子網頁 app，專為手機和長輩設計：主辦人開一個規劃、圈出可選的日期範圍；家人朋友點開連結、點日期表達可以／不行；主辦人一眼看出哪天最多人有空。 |
| **要解決什麼** | 類似 Doodle / When2meet，但預設邏輯反過來：每天預設為可以，點擊表示不行。只做二元投票、用 emoji 頭像取代帳號，流程簡單到長輩都能上手。 |
| **技術堆疊** | FastAPI · SQLite (WAL) · Jinja2 · 原生 JS。不用建置步驟、不用 Node、沒有帳號資料庫。一次 `pip install`，約 50 MB 記憶體，Raspberry Pi 上跑起來就很順。 |
| **狀態** | 維護中 |

## 運作方式

```
   host                                  visitor (phone)
    |  /admin  -> create plan              |
    |  share link /t/<slug>  ---------->   |  open link, optional name
    |                                      |  every day starts 可以 (green)
    |                                      |  tap -> 不行 (red), tap again -> back
    |  results table: emoji row per day <--|
    |  (who can attend; who can't is in the participant list)
```

加入規劃就代表「所有日期都可以」，系統只存「不行」的日期。最常見的情況（大多數人多數日子有空）就是 0 列資料。

每個日期方格用一排小 emoji 顯示誰可以出席（`🐸+2` 溢出顯示）。不可以的人不放進方格（混著排會讓受測長輩看得一頭霧水），改放在參與者名單裡。每個規劃都有一組猜不到的專屬連結（`/t/<slug>`）；主辦人要開幾個規劃都行。

功能細節：

- **點擊切換** — 每個可規劃的日期一開始都是綠色（可以）。點一下 → 紅色（不行）。再點一下 → 切換回來。不用填表單、不用拖曳選取，不會讓人搞不清狀況。
- **訪客不用帳號** — 訪客姓名可填可不填。身分記在簽章 cookie 裡；再回來的人投票還在。沒填名字的訪客，會從 24 個圖示裡拿到一個 emoji 暱稱（小花 🌸、小蛙 🐸、…）。
- **個人摘要** — 參與者名單把每個人「不行」的日期整理成壓縮範圍（`8/11、14–15`）；點一下展開完整明細。這樣設計，誤觸也不會改到狀態 —— 對長輩更安全。
- **跨月曆** — 日期範圍可以跨好幾個月；月曆垂直堆疊（桌機上是兩欄並排）。
- **截止收單 (Voting deadline)** — 每個規劃可選填截止日期（台灣時間，含當日）；時間到自動鎖住投票，另外也有手動關閉／重新開放的開關。
- **匿名切換** — 依規劃設定：顯示真名，或全部顯示 emoji 暱稱（主辦人看結果時一律顯示真名）。
- **多主辦人** — 一台實例可以有多個管理員帳號；每位主辦人只看得到、也只管得了自己的規劃。主辦人可以直接在結果表把某位參與者（連同他的投票）移除 —— 無痕視窗或清過 cookie 留下的幽靈身分特別好用。
- **首次造訪教學** — 3 步驟的導覽直接蓋在畫面上，按 `?` 按鈕可以再看一次。
- **雙語** — 預設繁體中文（台灣），可切換英文，偏好記在 cookie。
- **近即時** — 每 5 秒輪詢一次，分頁重新取得焦點時立刻刷新；所有回應都帶 `Cache-Control: no-store`，手機瀏覽器不會顯示過期的投票結果。

## 設計取捨

- **不做高亮模式** — 點參與者不會改變日曆的樣式（早期版本會；誤觸時讓受測長輩一頭霧水）。有沒有空的明細改用純文字範圍呈現。
- **時區** — 截止時間一律看 UTC+8（台灣），跟伺服器時區無關。

## 安全性

密碼用 scrypt 雜湊（stdlib），session 與訪客 token 都是 HMAC 簽章 cookie，管理員表單有 CSRF 保護，登入／加入端點也設了速率限制。程式只綁 loopback — 前面要接反向代理或 [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/)。

## 建置／執行

```bash
git clone https://github.com/<you>/tourplan && cd tourplan
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt          # Windows: .venv\Scripts\pip
.venv/bin/python -m uvicorn app.main:app --port 8100   # first start: see below
```

沒有預設登入帳號。首次啟動時（還沒有任何管理員），如果沒設 `TOURPLAN_ADMIN_PASSWORD`（至少 8 個字元；也可以另外設 `TOURPLAN_ADMIN_USER`，預設 `admin`），程式會拒絕啟動；有設的話就用它建立第一位管理員：

```bash
TOURPLAN_ADMIN_PASSWORD='something-long' .venv/bin/python -m uvicorn app.main:app --port 8100
```

開 `http://127.0.0.1:8100/admin` 登入，建立規劃、複製連結、分享出去。之後只要已有管理員，啟動時就會忽略這個變數 —— 可以拿掉。

## 環境設定

| 環境變數 | 預設值 | 意義 |
|---|---|---|
| `TOURPLAN_BASE_URL` | request-derived | 管理員「複製連結」按鈕用的公開基礎 URL；填 `https://` 開頭的值，也會一併啟用 `Secure` cookie 與 HSTS |
| `TOURPLAN_ADMIN_PASSWORD` | — | 只在第一次啟動用：第一位管理員的密碼（至少 8 個字元）。還沒有管理員時必填 |
| `TOURPLAN_ADMIN_USER` | `admin` | 只在第一次啟動用：第一位管理員的使用者名稱 |
| `TOURPLAN_MAX_VISITORS` | `60` | 每個規劃最多幾位參與者 |

所有狀態都在 `data/`：`tourplan.db`（SQLite）和 `secret.key`（cookie 簽章金鑰 —— 弄丟的話所有人都會被登出；外流的話任何人都能偽造 session）。

## 部署

完整步驟 —— Raspberry Pi / Debian 主機、強化的 systemd unit、Cloudflare Tunnel ingress、每日備份 —— 都放在 [docs/deploy.zh-TW.md](docs/deploy.zh-TW.md)。

簡單說：在主機上用上面的「建置／執行」步驟裝好，把 [`deploy/tourplan.service`](deploy/tourplan.service) 放到 `/etc/systemd/system/`，再用 Cloudflare Tunnel 接在 loopback 埠前面。unit 以一般使用者身分跑、作業系統是唯讀的，程式被入侵也動不到主機的其他部分。

## 專案結構

```
app/             FastAPI app (main.py, auth.py, db.py, i18n.py, icons.py)
app/static/      app.css, tour.js
app/templates/   Jinja2 pages (admin + visitor)
deploy/          tourplan.service
```

## 限制與待辦

下面是設計上的限制和待辦事項，都不是量測結果：

- **只綁 loopback** — 程式本身沒有 TLS，前面一定要有反向代理或 Cloudflare Tunnel。
- **截止時間固定 UTC+8（台灣）** — 不管伺服器時區都一樣，但也只能用這個時區。
- **規模沒量過** — 目前只有約 50 MB 記憶體和「Raspberry Pi 上跑起來就很順」這兩個說法。

## 授權

MIT — 詳見 [LICENSE](LICENSE)。
