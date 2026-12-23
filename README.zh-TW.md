[English](README.md) · **繁體中文**

# 揪日子 tourplan

約家族聚餐，難的是一半的親戚不肯註冊帳號。tourplan 是一個自架的小網頁：**每一天預設都是「可以」**，只要點掉你不行的那幾天。丟一個連結就能用，不用註冊，設計時抓的對象是群組裡最不會用手機的那一位。

<p><img src="docs/img/visitor-zh.png" width="360" alt="手機畫面：三週的日期大多是綠色，三天點成紅色，月曆下方列出每個人哪幾天不行"></p>

截圖裡的人和資料都是假的。格子的綠或紅是你自己的答案，小 emoji 和 `+3` 表示還有幾個人那天可以。

## 為什麼一開始全是綠的

Doodle、When2meet 是請你把可以的日子圈出來。親戚大多每天都滿有空的，所以這裡反過來問：加入就代表「每天都行」，資料庫只記「不行」的日子。永遠有空的人一列資料都不用存，更重要的是一下都不用點。

另外兩個設計，是看著長輩試用卡住之後改的：

- 日期格子裡只放**可以**出席的人。可以和不可以的圖示混在一格，他們看不懂。
- 點人名只會展開文字版的日期（`3/9–10、16`）。早期版本是直接在月曆上標示，一誤觸就像是答案被改掉了。

## 主辦人看到的畫面

<p><img src="docs/img/results-zh.png" width="720" alt="主辦人畫面：一天一列、一人一欄的勾叉表，六人全到的五天以藍底標示"></p>

一天一列、一人一欄，最右邊是可以的人數。人數最多的日子會標藍底，這個例子裡有五天是 6 人全到。名字上方的 × 會把那個人和他的投票一起刪掉，無痕視窗或清過 cookie 留下的分身就靠它清。

每個規劃有一組猜不到的專屬連結，另外有幾個開關：

- **截止日期**：可不填；含當天，以台灣時間計。也可以手動截止、再重新開放。
- **匿名**：訪客只看到 emoji 暱稱（小花 🌸、小蛙 🐸，共 24 個圖示），主辦人仍看得到真名。
- **姓名**：預設可以跳過，也可以改成必填。

同一套可以給好幾位主辦人用，各自只看得到自己的規劃。訪客第一次進來會看到三步驟教學；介面預設繁體中文，可切英文；身分記在簽章 cookie 裡，下次回來答案還在。

## 跑起來

```bash
git clone https://github.com/Hydr0neFN/tourplan && cd tourplan
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt          # Windows: .venv\Scripts\pip
TOURPLAN_ADMIN_PASSWORD='something-long' .venv/bin/python -m uvicorn app.main:app --port 8100
```

開 `http://127.0.0.1:8100/admin`，建一個規劃，把連結傳出去就好了。

系統沒有預設帳號。還沒有任何管理員時，沒設 `TOURPLAN_ADMIN_PASSWORD`（至少 8 個字元）程式就不啟動；管理員建好之後這個變數會被忽略，可以拿掉。

| 環境變數 | 預設值 | 意義 |
|---|---|---|
| `TOURPLAN_ADMIN_PASSWORD` | 無 | 只在第一次啟動用：第一位管理員的密碼 |
| `TOURPLAN_ADMIN_USER` | `admin` | 只在第一次啟動用：管理員的使用者名稱 |
| `TOURPLAN_BASE_URL` | 依請求推得 | 「複製連結」按鈕用的公開網址。填 `https://` 開頭的網址，會一併啟用 `Secure` cookie 與 HSTS |
| `TOURPLAN_MAX_VISITORS` | `60` | 每個規劃最多幾人 |

所有狀態都在 `data/`：`tourplan.db`（SQLite）和簽 cookie 用的 `secret.key`。金鑰弄丟，所有人會被登出；外流的話，任何人都能偽造 session。

## 放到網路上

程式本身沒有 TLS，沒特別指定的話只監聽 `127.0.0.1`。它也會直接相信前面那一層帶進來的用戶端 IP 標頭，所以前面要放反向代理或 [Cloudflare Tunnel](https://developers.cloudflare.com/cloudflare-one/connections/connect-networks/)，不要把埠直接開出去。

Raspberry Pi 的安裝步驟、限制過權限的 [systemd unit](deploy/tourplan.service)（一般使用者、唯讀系統，只有 `data/` 可寫）、tunnel 設定和每日備份，都寫在 [docs/deploy.zh-TW.md](docs/deploy.zh-TW.md)。

## 測試

先 `pip install -r requirements-dev.txt`，再跑 `python -m pytest -q`。不用先把服務開起來。

## 裡面怎麼做的

FastAPI、SQLite（WAL 模式）、Jinja2 和原生 JS，不用建置步驟。手機每 5 秒抓一次新資料，切回分頁時也會馬上抓；頁面和 API 回應都帶 `no-store`，不會看到舊的投票結果。密碼用 scrypt 雜湊，cookie 有 HMAC 簽章，管理表單有 CSRF 保護，登入和加入都按 IP 限速。大約吃 50 MB 記憶體，在 Raspberry Pi 上跑得很順。

截止時間固定用 UTC+8，不管伺服器時區是什麼。能撐多少人，沒有量過。

## 授權

MIT，見 [LICENSE](LICENSE)。
