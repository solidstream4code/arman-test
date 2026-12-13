# Arman Wellness Store — Copilot Instructions

Arman is a small full-stack app: a **Django 5 + Django REST Framework** backend (`backend/`,
the `store` app), a **FastAPI RAG assistant** (`rag/`), and a **Vue 3 + Vite** frontend
(`frontend/`, plain JavaScript — Pinia, vue-router, axios, leaflet).

## Stack conventions

- **Backend (Django/DRF):** Models → Serializers → Views → URLs live in `backend/store/`
  (`models.py`, `serializers.py`, `views.py`, `urls.py`); project config in `backend/config/`.
  Run management commands from `backend/` using its venv: `backend/venv/bin/python manage.py ...`.
  After a model change: `python manage.py makemigrations store` then `migrate`. Tests via
  `python manage.py test`.
- **RAG (FastAPI):** `rag/app.py` (endpoints), with `agent.py`, `embeddings.py`,
  `vectorstore.py`, `ingest.py`, `config.py`.
- **Frontend (Vue 3 + Vite):** source under `frontend/src/` (`.vue` SFCs, Pinia stores,
  vue-router, `axios` API calls). No TypeScript and **no code generation** — the frontend
  consumes the DRF API directly. Only build script is `npm run build`; there is no lint/test
  script, so a production build is the compile gate. Never edit generated output in
  `frontend/dist/` or `backend/staticfiles/`.
- **API contract:** because there is no codegen, a DRF serializer/endpoint change must land
  first, then the frontend `axios` calls are updated by hand to the new shape.

## Multi-agent workflow + CodePecker review gate

This checkout is set up to run **orchestrated, parallel coding agents gated by CodePecker**.

- **6-agent team** (`.github/agents/`): **Orchestrator** → **Planner** → parallel
  **Backend** + **Frontend** (Orchestrator reviews each via **Reviewer**) → **Auditor** (last).
  Orchestrator decomposes a feature, runs Backend (Python: `backend/` Django/DRF + `rag/`
  FastAPI) and Frontend (`frontend/src/` Vue) in parallel where independent, sequencing only the
  API-contract dependency (backend serializer/endpoint change → update frontend `axios` calls).
- **Review gate:** the **Orchestrator** calls the **Reviewer** on each worker's changed files
  as soon as that worker returns (the Backend/Frontend agents do not review themselves). Calling
  the Reviewer directly from the Orchestrator keeps it a first-level subagent, so the CodePecker
  MCP tool `review_and_remediate` is available in its session. The Reviewer runs **CodePecker**
  (`review_and_remediate`, MCP server `codepecker` in `.vscode/mcp.json`) on Python
  (`backend/**.py`, `rag/**.py`), `npm run build` on the frontend, and **appends every result to
  `run_log.jsonl`** at the repo root. Do not self-approve; block on any high-severity finding
  until it is remediated and the revised change is re-reviewed.
- **Audit (last):** the Orchestrator calls the **Auditor** last. It reads `run_log.jsonl`,
  aggregates the final state from those records (re-running CodePecker only where the log is
  missing/ambiguous), and writes `codepecker_audit_report.md` — per
  rule: passed / failed-then-fixed / still-fails, by dimension and severity, with a gate verdict.
- See `AGENTS_DEMO.md` at the repo root for run + demo steps.

### Default routing policy (workspace)

For this repository, implementation work must default to the multi-agent pipeline:

1. **Always route coding tasks through `Orchestrator` first.**
2. `Orchestrator` must call `Planner`, then dispatch `Backend`/`Frontend` in parallel when safe.
3. After each `Backend`/`Frontend` worker returns, `Orchestrator` calls `Reviewer` itself on
   that worker's changed files (the Reviewer logs every CodePecker result to `run_log.jsonl`).
4. `Orchestrator` must call `Auditor` **last** to emit `codepecker_audit_report.md`.
5. Do not bypass `Reviewer`/`Auditor` for "small" or "quick" edits.

Allowed exceptions (no Orchestrator required):

1. User asks a non-coding question (explanation, architecture Q&A, status, planning only).
2. User explicitly asks to bypass orchestration for a one-off local edit.

If the active chat agent is not `Orchestrator`, the assistant should still delegate the coding
request to `Orchestrator` using a subagent call and continue via that pipeline.
