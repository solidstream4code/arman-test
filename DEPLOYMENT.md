# Deployment guide — Netlify (frontend) + Oracle Cloud (backend)

Frontend → **Netlify** (static Vue). Backend → an **Oracle Cloud Always-Free VM** running
**Docker Compose**: Django + Gunicorn, Postgres, and Caddy (automatic HTTPS).

```
 Browser ──HTTPS──► Netlify (Vue)
    │
    └──HTTPS API──► Oracle VM ──► Caddy (TLS) ──► Django/Gunicorn ──► Postgres
                                     │                                  
                                     └── serves /media (uploaded files, persistent volume)
```

Everything (database + uploaded files) lives on the VM's **persistent disk** — no external
database or object storage required. The free Ampere VM (4 cores / 24 GB RAM) is plenty.

---

## 0. Prerequisites

- Project pushed to **GitHub** (`.env`, `venv`, `node_modules`, `db.sqlite3`, media are gitignored).
- An **Oracle Cloud** account (free).
- A **domain or free subdomain** for the backend — the frontend is HTTPS, so the API must be
  HTTPS too. A free **DuckDNS** subdomain (e.g. `armanwellness.duckdns.org`) works great.

```bash
cd /Users/abdul4code/Desktop/Arman
git init && git add . && git commit -m "Arman Wellness store"
git branch -M main && git remote add origin https://github.com/<you>/arman-wellness.git
git push -u origin main
```

---

## 1. Create the Oracle Cloud VM

1. OCI Console → **Compute → Instances → Create instance**.
2. **Image:** Canonical **Ubuntu 22.04**.
3. **Shape:** **Ampere (Arm) VM.Standard.A1.Flex** — set e.g. 2 OCPU / 12 GB (Always Free covers
   up to 4 OCPU / 24 GB). (An AMD `E2.1.Micro` also works but is small.)
4. **SSH keys:** upload your public key (or let it generate one) so you can `ssh ubuntu@<ip>`.
5. Create it and note the **public IP**.

### Open the firewall (TWO places — this is the #1 OCI gotcha)
**a) OCI Security List / NSG:** VCN → your subnet → Security List → **Add Ingress Rules**:
- Source `0.0.0.0/0`, TCP **80**
- Source `0.0.0.0/0`, TCP **443**

**b) The VM's own firewall** (Oracle Ubuntu images block everything but SSH by default):
```bash
ssh ubuntu@<public-ip>
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 80  -j ACCEPT
sudo iptables -I INPUT 6 -m state --state NEW -p tcp --dport 443 -j ACCEPT
sudo netfilter-persistent save
```

---

## 2. Point your domain at the VM

Create an **A record** for your backend domain → the VM's public IP.
- DuckDNS: set your subdomain's IP to the VM IP.
- Own domain: add `A  api  <public-ip>`.

Verify: `ping api.yourdomain.com` resolves to the VM IP before continuing (Caddy needs this to
get a TLS certificate).

---

## 3. Install Docker on the VM

```bash
ssh ubuntu@<public-ip>
curl -fsSL https://get.docker.com | sudo sh
sudo usermod -aG docker ubuntu
# log out & back in so the group applies
exit && ssh ubuntu@<public-ip>
docker --version && docker compose version
```

---

## 4. Deploy the backend

```bash
git clone https://github.com/<you>/arman-wellness.git
cd arman-wellness
cp .env.production.example .env
nano .env          # fill in the values below
docker compose up -d --build
```

Fill in `.env`:

| Variable | Value |
|---|---|
| `BACKEND_DOMAIN` | `api.armanwellness.duckdns.org` (must match the A record) |
| `POSTGRES_PASSWORD` | a strong DB password |
| `DJANGO_SECRET_KEY` | long random string (`python3 -c "import secrets;print(secrets.token_urlsafe(64))"`) |
| `DJANGO_ALLOWED_HOSTS` | your backend domain |
| `CSRF_TRUSTED_ORIGINS` | `https://<backend-domain>,https://<netlify-site>` |
| `CORS_ALLOWED_ORIGINS` | `https://<netlify-site>` (fill after step 5) |
| `DJANGO_SUPERUSER_USERNAME` / `_PASSWORD` / `_EMAIL` | your admin login (auto-created on first boot) |
| `USE_S3` | `false` (media stays on the VM disk) |
| `WHATSAPP_*` | copy from your local `backend/.env` |

On `docker compose up`, the stack: starts Postgres, builds the Django image, runs migrations,
creates the admin, launches Gunicorn, and Caddy fetches a Let's Encrypt certificate for your
domain. Check it:
```bash
docker compose ps
docker compose logs -f web      # watch boot
curl https://api.yourdomain.com/api/store-config/   # should return JSON
```

> First HTTPS request may take ~30s while Caddy issues the certificate.

---

## 5. Deploy the frontend on Netlify

1. Netlify → **Add new site → Import from GitHub** → your repo.
2. **Base directory:** `frontend` · **Build:** `npm run build` · **Publish:** `dist`.
3. Env var: **`VITE_API_BASE` = `https://api.yourdomain.com`** (no trailing slash).
4. Deploy → you get e.g. `https://arman-wellness.netlify.app`.

Then go back and finish the backend's CORS:
```bash
# on the VM, edit .env:
CORS_ALLOWED_ORIGINS=https://arman-wellness.netlify.app
CSRF_TRUSTED_ORIGINS=https://api.yourdomain.com,https://arman-wellness.netlify.app
# apply:
docker compose up -d
```

---

## 6. Verify end-to-end

1. Open the Netlify site → store loads.
2. Place a test order with a payment-proof image → image is saved on the VM and shows in admin.
3. Log in at `https://<netlify-site>/admin/login` with your `DJANGO_SUPERUSER_*` creds.
4. Confirm the order → WhatsApp notification arrives → print a receipt.
5. Change the admin password in **Account Settings**.

---

## Day-2 operations

| Task | Command (in `~/arman-wellness` on the VM) |
|---|---|
| Deploy new code | `git pull && docker compose up -d --build` |
| View logs | `docker compose logs -f web` |
| Restart | `docker compose restart` |
| Stop | `docker compose down` (keeps data) |
| **Back up the database** | `docker compose exec db pg_dump -U arman arman > backup_$(date +%F).sql` |
| Back up media | `docker compose cp web:/app/media ./media-backup` |
| Create another admin | `docker compose exec web python manage.py createsuperuser` |

> **Back up regularly.** All data lives on the VM. If the instance is terminated, it's gone
> unless you have backups (or move media to R2 by setting `USE_S3=true` + `AWS_*`).

---

## Troubleshooting

- **Caddy can't get a certificate** → DNS A record must point to the VM IP, and ports 80/443
  must be open in **both** the OCI Security List **and** the VM's iptables (Step 1).
- **CORS error in browser** → `CORS_ALLOWED_ORIGINS` must exactly match the Netlify origin; run
  `docker compose up -d` after editing `.env`.
- **DisallowedHost / 400** → add the backend domain to `DJANGO_ALLOWED_HOSTS`.
- **`docker compose` says variable missing** → ensure `BACKEND_DOMAIN` and `POSTGRES_PASSWORD`
  are set in `.env`.
- **Images don't load** → confirm `USE_S3=false` and that requests to `https://<domain>/media/...`
  return the file (Caddy serves them).
- **Frontend 404 on refresh** → `frontend/public/_redirects` handles SPA routing (ships in `dist`).

---

### Frontend env (Netlify): `VITE_API_BASE`
### Backend env (VM `.env`): see `.env.production.example`
