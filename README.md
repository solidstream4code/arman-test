# Arman Wellness Enterprise — Store Management System

[![CI](https://github.com/solidstream4code/arman-test/actions/workflows/ci.yml/badge.svg)](https://github.com/solidstream4code/arman-test/actions/workflows/ci.yml)

> *Nurturing health. Perfecting Skin.*

A complete inventory, sales, and customer-facing store management system with an **admin portal** and a **customer store**.

- **Backend:** Django + Django REST Framework + SQLite
- **Frontend:** Vue 3 + Vite + Pinia + Vue Router + Axios
- **Auth:** DRF Token authentication (single admin)
- **Theme:** Sky blue + white, clean & minimal, light mode is used

---

## Project structure

```
Arman/
├── backend/                 # Django project
│   ├── config/              # settings, urls, wsgi
│   │   └── settings.py      # ← STORE_CONFIG (branding, bank accounts, pickup/delivery notes)
│   ├── store/               # main app
│   │   ├── models.py        # Category, Supplier, Product, Customer, Order, OrderItem,
│   │   │                    #   Restock, Expense, Receipt
│   │   ├── serializers.py
│   │   ├── views.py         # viewsets + checkout + dashboard + restock + receipts
│   │   ├── urls.py
│   │   ├── admin.py
│   │   └── management/commands/seed.py
│   ├── media/               # uploaded product images & payment proofs
│   ├── requirements.txt
│   └── manage.py
└── frontend/                # Vue 3 SPA
    └── src/
        ├── api.js           # axios instance (token interceptor)
        ├── router/          # routes + auth guard
        ├── stores/          # auth, cart, config, toast (Pinia)
        ├── layouts/         # AdminLayout, StoreLayout
        ├── components/      # Logo, ProductCard, Modal, StatusBadge, …
        └── views/
            ├── admin/       # Login, Dashboard, Products, Categories, Stock,
            │                #   Orders, OrderDetail, Receipt, Customers, Suppliers, …
            └── store/       # Landing, Products, ProductDetail, Cart, Checkout, OrderSuccess
```

---

## Continuous integration

Every push to `main` and every pull request runs `.github/workflows/ci.yml`:
backend checks against Postgres 17, the frontend build, Kustomize + kubeconform
on every overlay, and image builds with a Trivy scan. Run the same checks
locally with `make ci`.

## Running locally

### 1. Backend (Django)

```bash
cd backend
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

python manage.py migrate
python manage.py seed             # creates admin + sample data
python manage.py runserver        # http://127.0.0.1:8000
```

`seed` creates an admin user **`admin` / `admin12345`** plus sample categories, a supplier, 7 products, and one satisfied order so the dashboard isn't empty.

To create your own admin instead:

```bash
python manage.py createsuperuser
```

### 2. Frontend (Vue)

```bash
cd frontend
npm install
npm run dev                       # http://localhost:5173
```

Open **http://localhost:5173** for the customer store, and **http://localhost:5173/admin/login** for the admin portal.

> The frontend talks to `http://127.0.0.1:8000` by default. To point elsewhere, set `VITE_API_BASE` (e.g. create `frontend/.env` with `VITE_API_BASE=https://api.example.com`).

---

## Key business rules (as configured)

| Rule | Behaviour |
|------|-----------|
| **Stock reduction** | Reduced when admin **confirms payment**; restored automatically if a confirmed/satisfied order is later cancelled or refunded. |
| **Restock** | Adds quantity and updates the **selling price for all units**; the batch cost is recorded as an inventory expense (existing stock cost unchanged). |
| **Product delete** | **Soft delete** (archive) when the product has order history, so receipts/history stay intact. Hard delete only if never ordered. |
| **Delivery fee** | **Not tracked in the system** — arranged separately and the customer is contacted after ordering. Not shown on the receipt. |
| **WhatsApp** | Dashboard order with a **click-to-chat link** to the admin number (prefilled order summary). No paid API. |
| **Accounting** | Profit = satisfied sales − cost of goods sold − operating expenses (restock = inventory cost, not operating). |
| **Order statuses** | `pending → payment_uploaded → confirmed → satisfied`, plus `cancelled` and `refunded`. |
| **Payment proof** | JPG / PNG / WEBP / PDF, **max 25 MB**. |
| **Customers** | Auto-created at checkout, matched by WhatsApp number. |

### Bank accounts shown at checkout
- **Moniepoint** — Arman Wellness Enterprise — `6986514194`
- **United Bank of Africa** — Arman Wellness Enterprise — `1029810074`

All branding, contact details, pickup/delivery notes and bank accounts live in **`backend/config/settings.py → STORE_CONFIG`** — edit there to rebrand.

---

## WhatsApp order notifications (automatic)

When a customer places an order, the vendor can be notified automatically on WhatsApp via the **Meta WhatsApp Cloud API**. This is **disabled by default** — the store works fully without it — and turns on once you add credentials.

### Setup
1. In `backend/`, copy the example env file: `cp .env.example .env`
2. At <https://developers.facebook.com> → your app → **WhatsApp → API Setup**, get:
   - **Phone number ID** → `WHATSAPP_PHONE_NUMBER_ID`
   - A **permanent access token** (System User, `whatsapp_business_messaging`) → `WHATSAPP_ACCESS_TOKEN`
   - Set `WHATSAPP_RECIPIENT` to the vendor's number that should receive alerts (international digits, no `+`).
3. In **WhatsApp Manager → Message Templates**, create a **Utility** template named `order_notification` (English) with this body and six `{{n}}` variables:
   ```
   New order {{1}}
   Customer: {{2}} ({{3}})
   Items: {{4}}
   Total: {{5}}
   Fulfillment: {{6}}
   ```
   (1 = order number, 2 = customer, 3 = phone, 4 = items, 5 = total, 6 = pickup/delivery)
4. Once the template is **approved**, set `WHATSAPP_ENABLED=true` and restart Django.

### Notes
- Sending happens in a **background thread** — checkout is never delayed, and any WhatsApp/API error is logged without affecting the order.
- For quick testing you can set `WHATSAPP_USE_TEMPLATE=false` to send a plain-text message instead — but that only delivers if the vendor messaged the business number within the last 24 hours (template mode has no such limit).
- The admin **Order Detail** page also keeps a manual **"Notify on WhatsApp"** click-to-chat button as a backup.

---

## Admin workflow

1. Customer browses the store, adds to cart, checks out (pickup or delivery), uploads payment proof.
2. Order appears in **Admin → Orders** as *Payment Uploaded*.
3. Admin opens the order, reviews the proof, clicks **Confirm payment** → stock is deducted.
4. Admin clicks **Mark satisfied** → counts toward sales/profit.
5. Admin clicks **Generate receipt** → printable receipt (regeneratable any time from the satisfied order).

---

## API overview

Base URL: `/api/`

- **Auth:** `POST /auth/login/`, `POST /auth/logout/`, `GET /auth/me/`
- **Products:** `GET/POST /products/`, `GET/PUT/PATCH/DELETE /products/:id/`, `GET /products/search/`, `POST /products/:id/restock/`, `GET /products/:id/restock-history/`
- **Categories:** `GET/POST /categories/`, `PUT/DELETE /categories/:id/`
- **Suppliers:** `GET/POST /suppliers/`, `PUT/DELETE /suppliers/:id/`
- **Orders:** `GET/POST /orders/`, `GET /orders/:id/`, `PATCH /orders/:id/status/`, `GET /orders/satisfied|pickup|delivery/`, `GET /orders/:id/receipt/`, `PATCH /orders/:id/generate-receipt/`
- **Customers:** `GET /customers/`, `GET /customers/:id/`, `GET /customers/:id/orders/` (search via `?search=`)
- **Checkout (public):** `POST /checkout/` (multipart)
- **Store config (public):** `GET /store-config/`
- **Dashboard:** `GET /dashboard/summary/`

Public (no auth): product listing/detail/search, categories list, checkout, store config. Everything else requires the admin token.

---

## Moving to PostgreSQL later

Swap the `DATABASES` block in `config/settings.py` for a Postgres config, `pip install psycopg[binary]`, then `migrate`. All models are standard Django ORM, so no code changes are required.

---

## Notes & future improvements

- The customer "highest sold / popular" sections currently mirror the recent-products list; wire them to sales aggregates if you want true popularity ranking.
- Add online payment (Paystack/Flutterwave) later — the checkout already isolates payment as its own step.
- Add staff roles/permissions if more than one admin is ever needed.
- Replace the round **AW** placeholder logo (in `components/Logo.vue`, `index.html` favicon, and the receipt) with the real logo when available.
- For production: set `DEBUG=False`, a real `SECRET_KEY`, restrict `ALLOWED_HOSTS`/`CORS_ALLOWED_ORIGINS`, and serve media via proper storage.
