---
title: Arman Wellness Assistant
emoji: 💬
colorFrom: blue
colorTo: indigo
sdk: docker
app_port: 7860
pinned: false
---

# Arman Wellness — RAG Shopping Assistant

A friendly, customer-centric AI assistant ("Ava") that engages shoppers, learns
their symptoms/goals, and recommends matching products from the Arman Wellness
store. Built to run as a **single free Docker container** (e.g. a Hugging Face
Space).

## How it works

1. **Knowledge base** — on startup it pulls every public product from the store
   API (`STORE_API_URL/api/products/`), cleans the descriptions, and embeds them
   with a local `fastembed` model. Vectors go into the configured vector store
   (`VECTOR_BACKEND`): a built-in in-memory cosine index (default for small free
   hosts) or **Weaviate** (embedded or a Weaviate Cloud cluster).
2. **Conversation** — a Groq LLM (Llama 3.3, OpenAI-compatible) greets the
   customer and asks caring clarifying questions until it understands the need.
3. **Retrieval + recommend** — it calls the `search_store` tool, which vector-
   searches Weaviate, and recommends the matching products.
4. **Fallback** — if nothing matches closely enough, it refers the customer to
   call the store instead of guessing.

## Endpoints

| Method | Path        | Purpose                                             |
|--------|-------------|-----------------------------------------------------|
| GET    | `/health`   | Readiness + product count                           |
| POST   | `/chat`     | `{ "messages": [{ "role": "user", "content": "…" }] }` → `{ reply, products }` |
| POST   | `/reindex`  | Rebuild the knowledge base (header `x-reindex-token`) |

## Deploy on Render (free)

The repo ships a `render.yaml` blueprint. The free web service has **512 MB RAM**,
so it uses the built-in `memory` vector backend (perfect for a small catalogue).

1. Get a free Groq key at <https://console.groq.com>.
2. Render Dashboard → **New → Blueprint** → connect this GitHub repo. Render reads
   `render.yaml` and creates the service from `rag/Dockerfile`.
   (Or: **New → Web Service**, pick the repo, set **Root Directory** = `rag`,
   Runtime **Docker**, Instance **Free**.)
3. When prompted, set the secret env vars:
   - `GROQ_API_KEY` — your Groq key
   - `REINDEX_TOKEN` — any long random string
4. Deploy. Render serves it at `https://<service-name>.onrender.com` on the port
   it injects via `$PORT` (the container honours it automatically).
5. Point the website at it: set `VITE_ASSISTANT_URL` = that URL in Netlify, then
   redeploy the frontend.

> Free Render services **spin down when idle**, so the first request after a nap
> is slow (cold start rebuilds the index). Fine for a store assistant. Upgrade to
> a paid instance to keep it always-on.

### Want Weaviate specifically?

Set `VECTOR_BACKEND=weaviate` and, because embedded Weaviate needs more than
512 MB, add a free **Weaviate Cloud** cluster: `WEAVIATE_URL` + `WEAVIATE_API_KEY`.

## Deploy on Oracle Cloud (free, always-on)

Do **not** put this on the 1 GB `E2.1.Micro` running the store backend — it's
already memory-constrained. Use a separate **Always-Free Ampere A1** instance
(up to 4 OCPU / 24 GB RAM). With that much RAM you can run embedded **Weaviate**,
and there are no cold starts.

1. **Create the VM**: OCI Console → Compute → Instances → Create. Shape
   `VM.Standard.A1.Flex` (e.g. 1 OCPU / 6 GB), image Ubuntu 22.04. Save the SSH key.
2. **Networking**: add ingress rules for TCP **80** and **443** in the subnet's
   security list, and open them on the box: `sudo ufw allow 80,443/tcp`.
3. **DNS**: add an `A` record `assistant.arman.com.ng` → the VM's public IP.
4. **Install Docker**: `curl -fsSL https://get.docker.com | sudo sh && sudo usermod -aG docker $USER` (re-login).
5. **Deploy**:
   ```bash
   git clone <your-repo> && cd <repo>/rag
   cp .env.example .env      # set GROQ_API_KEY, REINDEX_TOKEN; VECTOR_BACKEND=weaviate is fine here
   docker compose up -d --build
   ```
   `docker-compose.yml` runs the assistant behind **Caddy**, which auto-issues
   HTTPS for `assistant.arman.com.ng` (edit `Caddyfile` if your domain differs).
6. Point the website at it: `VITE_ASSISTANT_URL=https://assistant.arman.com.ng`
   in Netlify, then redeploy the frontend.

> The Ampere A1 image is ARM64; the `python:3.11-slim` base and all wheels
> (onnxruntime/fastembed/weaviate-client/numpy) support ARM64, so it builds on
> the VM as-is.
>
> **Bonus:** you could instead migrate the *whole* stack (Django + Postgres +
> Caddy + assistant) onto one Ampere A1 box — that also permanently fixes the
> backend's out-of-memory downtime.

### Alternative: Hugging Face Spaces (Docker)

Upload the `rag/` contents to a Docker Space (app port **7860**, set the same env
vars). Note HF's Docker SDK may require a paid plan.

### Refreshing the catalogue

After adding/editing products, refresh the assistant's knowledge:

```bash
curl -X POST https://<your-space>.hf.space/reindex -H "x-reindex-token: YOUR_TOKEN"
```

(The knowledge base also rebuilds automatically every time the Space restarts.)

## Run locally

```bash
cd rag
cp .env.example .env         # add your GROQ_API_KEY
pip install -r requirements.txt
uvicorn app:app --port 7860
# then: curl -s localhost:7860/health
```

## Configuration

See `.env.example` — everything (LLM provider, store URL, Weaviate location,
retrieval thresholds, CORS) is env-driven. To use a managed **Weaviate Cloud**
cluster instead of the embedded one, set `WEAVIATE_URL` + `WEAVIATE_API_KEY`.
