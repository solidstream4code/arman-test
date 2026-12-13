# Deployment guide — Backend on Windows (native) + Frontend on Netlify

Run the Django backend **directly on a Windows PC** (no Docker) using **Waitress**, exposed to
the public internet over HTTPS, with the storefront on **Netlify**.

```
 Customer browser ──HTTPS──► Netlify (Vue storefront)
        │
        └──HTTPS API──► your domain ──► Windows PC
                                          └─ Waitress → Django (API + static + media)
                                          └─ SQLite database (a file on disk)
```

- **WSGI server:** Waitress (Gunicorn is Linux-only).
- **Database:** SQLite by default (a single file — simplest; Postgres optional).
- **Public HTTPS:** **Cloudflare Tunnel** (recommended — no router setup) *or* Caddy + port-forwarding.
- Both run as **Windows Services** so they start automatically on boot.

---

## 0. Prerequisites
- Windows 10/11 (or Windows Server) that **stays powered on**.
- A **domain** (or free subdomain). With Cloudflare Tunnel you'll add the domain to a free
  Cloudflare account.
- The project on the PC (via Git, or download the repo ZIP from GitHub and extract to `C:\arman`).

---

## 1. Install Python
1. Download **Python 3.12** from https://www.python.org/downloads/windows/
2. Run the installer → **tick "Add python.exe to PATH"** → Install.
3. Verify in **Command Prompt**: `python --version`

---

## 2. Create the backend environment file
1. In `C:\arman\backend`, copy `.env.example` to **`.env`** (open in Notepad).
2. Set the production values:

```
DJANGO_DEBUG=false
DJANGO_SECRET_KEY=<long random string>
DJANGO_ALLOWED_HOSTS=api.yourdomain.com
CORS_ALLOWED_ORIGINS=https://your-site.netlify.app
CSRF_TRUSTED_ORIGINS=https://api.yourdomain.com,https://your-site.netlify.app
SECURE_SSL_REDIRECT=false      # HTTPS is enforced by Cloudflare/Caddy at the edge

DJANGO_SUPERUSER_USERNAME=admin
DJANGO_SUPERUSER_PASSWORD=<strong password>
DJANGO_SUPERUSER_EMAIL=nafisatabdulhakeem0808@gmail.com

USE_S3=false                   # media stored on this PC's disk

# WhatsApp (copy from the values you already use)
WHATSAPP_ENABLED=true
WHATSAPP_PHONE_NUMBER_ID=...
WHATSAPP_ACCESS_TOKEN=...
WHATSAPP_RECIPIENT=2348140232635
WHATSAPP_USE_TEMPLATE=true
WHATSAPP_TEMPLATE_NAME=order_notification
```

> Generate a secret key: in Command Prompt run
> `python -c "import secrets;print(secrets.token_urlsafe(64))"`
> Leaving `DATABASE_URL` unset means SQLite (a file at `backend\db.sqlite3`).

---

## 3. Set up the backend (one time)
Double-click **`windows\setup.bat`** (or run it in a terminal). It creates the virtual
environment, installs dependencies, runs migrations, collects static files, and creates your
admin from the `.env` values.

Then test it: double-click **`windows\run-backend.bat`** and open
`http://localhost:8000/api/store-config/` — you should see JSON. Press Ctrl+C to stop.

---

## 4. Expose it to the internet over HTTPS

### Option A — Cloudflare Tunnel (recommended; no router/firewall changes)
Works even on home internet / behind CGNAT, and HTTPS is automatic.

1. Create a free **Cloudflare** account and **add your domain** (follow Cloudflare's nameserver step).
2. Install cloudflared: in an **Admin** PowerShell run `winget install Cloudflare.cloudflared`
   (or download the `.msi` from Cloudflare).
3. Authenticate and create the tunnel:
   ```powershell
   cloudflared tunnel login
   cloudflared tunnel create arman
   cloudflared tunnel route dns arman api.yourdomain.com
   ```
4. Create `C:\Users\<you>\.cloudflared\config.yml`:
   ```yaml
   tunnel: arman
   credentials-file: C:\Users\<you>\.cloudflared\<tunnel-id>.json
   ingress:
     - hostname: api.yourdomain.com
       service: http://localhost:8000
     - service: http_status:404
   ```
5. Install it as a service so it's always on:
   ```powershell
   cloudflared service install
   ```
   Your API is now live at `https://api.yourdomain.com` → forwarded to Waitress. Skip to step 5.

### Option B — Caddy + router port-forwarding
Use this if you'd rather self-host TLS and you control the router.
1. Install Caddy: `winget install CaddyServer.Caddy` (or download `caddy.exe`).
2. Edit **`windows\Caddyfile`** — replace `<BACKEND_DOMAIN>` with your domain and `<MEDIA_PATH>`
   with `C:\arman\backend\media`.
3. **Router:** forward external TCP **80** and **443** to this PC's local IP.
4. **Windows Firewall:** allow inbound 80 and 443 (Windows Defender Firewall → Advanced →
   Inbound Rules → New Rule → Port).
5. **DNS:** point an A record for your domain to your public IP (use DuckDNS if your IP is dynamic).
6. Test: `caddy run --config windows\Caddyfile` (it fetches an HTTPS cert automatically).

---

## 5. Run as Windows Services (auto-start on boot) with NSSM
So the backend (and Caddy, if Option B) keep running after reboot, managed from the Services GUI.

1. Download **NSSM** from https://nssm.cc/download, extract `nssm.exe` (use the `win64` one).
2. Open **Admin Command Prompt** and run `nssm install ArmanBackend`. In the GUI window:
   - **Path:** `C:\arman\backend\venv\Scripts\waitress-serve.exe`
   - **Startup directory:** `C:\arman\backend`
   - **Arguments:** `--listen=127.0.0.1:8000 --threads=8 config.wsgi:application`
   - Click **Install service**.
3. (Option B only) `nssm install ArmanCaddy`:
   - **Path:** `C:\Program Files\Caddy\caddy.exe` (or wherever caddy.exe is)
   - **Arguments:** `run --config C:\arman\windows\Caddyfile`
   - **Startup directory:** `C:\arman\windows`
   (Cloudflare Tunnel from Option A is already a service from `cloudflared service install`.)
4. Open **`services.msc`** → start **ArmanBackend** (and ArmanCaddy). Set both to **Automatic**.

---

## 6. Frontend on Netlify
1. Netlify → **Add new site → Import from GitHub** → your repo.
2. **Base directory:** `frontend` · **Build:** `npm run build` · **Publish:** `dist`.
3. Env var: **`VITE_API_BASE` = `https://api.yourdomain.com`** (no trailing slash).
4. Deploy. Then make sure `CORS_ALLOWED_ORIGINS` in `backend\.env` matches the Netlify URL and
   **restart the ArmanBackend service** (`services.msc` → right-click → Restart).

---

## 7. Verify
1. Open the Netlify site → store loads.
2. Place a test order with a payment-proof image → it appears in the admin and the image opens.
3. Log in at `https://<netlify-site>/admin/login` with your `DJANGO_SUPERUSER_*` credentials.
4. Confirm the order → WhatsApp arrives → print a receipt.
5. Change the admin password in **Account Settings**.

---

## Day-2 operations

| Task | How |
|---|---|
| Start/stop/restart | `services.msc` → ArmanBackend (and ArmanCaddy) |
| **Back up data** | Copy `backend\db.sqlite3` **and** the `backend\media\` folder somewhere safe (script it with Task Scheduler) |
| Update to new code | `git pull` → `windows\setup.bat` again (re-installs, migrates, collectstatic) → restart ArmanBackend |
| View errors | NSSM can redirect stdout/stderr to a log file (NSSM → service → I/O tab), or check Event Viewer |
| Keep PC awake | Settings → Power → set "Sleep" to **Never** for plugged-in |

> **Backups matter** — all data lives on this PC. A nightly copy of `db.sqlite3` + `media\`
> protects you against disk failure.

---

## Troubleshooting
- **Site works locally but not from the internet** → with Cloudflare Tunnel, confirm the
  `cloudflared` service is running and `config.yml` points to `http://localhost:8000`. With Caddy,
  confirm router port-forward + firewall + DNS.
- **CORS error in browser** → `CORS_ALLOWED_ORIGINS` must equal the Netlify origin exactly;
  restart ArmanBackend after editing `.env`.
- **400 / DisallowedHost** → add your domain to `DJANGO_ALLOWED_HOSTS`.
- **Redirect loop** → ensure `SECURE_SSL_REDIRECT=false` in `.env` (HTTPS is handled at the edge).
- **Images don't load** → with `USE_S3=false`, Waitress serves `/media` itself; confirm the file
  exists under `backend\media\` and `https://api.yourdomain.com/media/...` returns it.
- **Service won't start** → run `windows\run-backend.bat` manually to see the error; usually a
  missing value in `.env` or venv not created (re-run `setup.bat`).
- **Want Postgres instead of SQLite** → install PostgreSQL for Windows, create a database, and set
  `DATABASE_URL=postgresql://user:pass@localhost:5432/arman` in `.env`, then restart.
