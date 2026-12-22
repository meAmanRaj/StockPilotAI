# StockPilot AI — Intelligent Inventory & Order Management System

**StockPilot AI** is a full-stack, multi-tenant inventory and order management platform featuring an interactive **3D warehouse digital twin** (Three.js / React Three Fiber), **role-based access control**, **atomic PostgreSQL stock transactions**, **automated replenishment recommendations**, and a **Gemini + PostgreSQL `pgvector` RAG AI Copilot**.

---

## Architecture Overview

StockPilot AI is packaged as a unified web service in production (via the multi-stage [Dockerfile](file:///Users/amanraj/Developer/StockPilotAI/Dockerfile)) and runs cleanly as decoupled Vite + FastAPI services in local development:

1. **Frontend (`frontend/`):** React 18, TypeScript, Vite, Three.js / React Three Fiber (with automatic 2D WebGL fallback), Recharts, `react-markdown` + `remark-gfm`, and custom obsidian-midnight glassmorphism CSS.
2. **Backend (`backend/app/`):**
   - **Routes (`app/api/routes/`):** Thin HTTP layer handling validation, pagination, and auth dependencies (`get_current_user`, `require_admin`).
   - **Schemas (`app/schemas/`):** Pydantic v2 request/response contracts.
   - **Services (`app/services/`):** Workspace-isolated business logic, row-locked atomic inventory transactions, replenishment math, and the Gemini + `pgvector` RAG pipeline.
   - **Models (`app/models/`):** SQLAlchemy 2.x ORM models with composite unique constraints, check constraints, and B-tree / HNSW vector indexes.
   - **Core & DB (`app/core/`, `app/db/`):** `pydantic-settings` config, `bcrypt` + `PyJWT` security, structured JSON error handling, and SPA static serving fallback.

---

## Database Relationships

Every tenant-owned table carries a `workspace_id` foreign key pointing to `workspaces.id` so queries are strictly isolated per workspace:

- **Workspace (1) → (Many) Users:** Scoped accounts with `admin` or `employee` roles.
- **Workspace (1) → (Many) Suppliers:** Vendor directory with lead times.
- **Workspace (1) → (Many) Products:** Unique `(workspace_id, sku)` constraint, non-negative stock/price checks, and optional `default_supplier_id`.
- **Workspace (1) → (Many) PurchaseOrders → (Many) PurchaseOrderItems:** Tracks `pending_approval → approved/rejected → received` with `requested_by_id`, `approved_by_id`, and `received_by_id`.
- **Workspace (1) → (Many) ActivityLogs:** Immutable audit trail for stock adjustments, order lifecycle events, and AI queries.
- **Workspace (1) → (Many) KnowledgeDocuments:** Stores `pgvector` `Vector(768)` embeddings with an HNSW cosine index and SHA-256 `content_hash` deduplication.

---

## REST APIs (`/api/v1`)

Interactive OpenAPI docs are served at `/docs` and `/redoc`, with `/health` verifying API + PostgreSQL connectivity.

- **Auth & Team:** `POST /api/v1/auth/register`, `POST /api/v1/auth/login`, `GET /api/v1/auth/me`, `GET/POST /api/v1/auth/users` (Admin)
- **Products & Stock:** `GET/POST /api/v1/products`, `GET /api/v1/products/low-stock`, `GET/PATCH/DELETE /api/v1/products/{id}`, `POST /api/v1/products/{id}/adjust-stock`
- **Suppliers:** `GET/POST /api/v1/suppliers`, `GET/PATCH/DELETE /api/v1/suppliers/{id}`
- **Purchase Orders:** `GET/POST /api/v1/orders`, `GET /api/v1/orders/{id}`, `POST /api/v1/orders/{id}/approve` (Admin), `POST /api/v1/orders/{id}/reject` (Admin), `POST /api/v1/orders/{id}/receive`
- **Analytics & Demo:** `GET /api/v1/analytics/dashboard`, `GET /api/v1/analytics/recommendations`, `GET /api/v1/analytics/activity-logs`, `POST /api/v1/demo/seed`
- **AI Copilot & RAG:** `GET /api/v1/ai/status`, `POST /api/v1/ai/sync`, `POST /api/v1/ai/ask`

---

## RAG Workflow (Gemini + PostgreSQL `pgvector`)

1. **Incremental Indexing (`POST /api/v1/ai/sync`):** Converts workspace products, suppliers, purchase orders, and non-AI activity logs into canonical text chunks. Computes SHA-256 hashes and embeds only new or modified records via `gemini-embedding-001` (`768` dimensions) into `knowledge_documents`.
2. **Relevant Retrieval:** Embeds the user's question and queries `pgvector` cosine distance (`<=>`), excluding `ai.*` query logs and low-relevance noise so prior questions never pollute retrieval.
3. **Fresh SQL Grounding:** Combines retrieved `pgvector` context with **fresh authorized SQL records** (live quantities, dashboard KPIs, and advisory replenishment calculations).
4. **Grounded Generation & Rate Limiting:** Calls `gemini-3.5-flash-lite` under a per-workspace sliding-window rate limit (`AI_RATE_LIMIT_PER_MINUTE`, returning `429` if exceeded) and renders responses in secure Markdown with cited `pgvector` sources.

---

## Local Setup Commands

### Backend
```bash
cd StockPilotAI
cp .env.example backend/.env   # Fill DATABASE_URL, JWT_SECRET, GEMINI_API_KEY
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend
```bash
cd StockPilotAI/frontend
npm install
npm run dev
```

### Tests & Production Build
```bash
# Backend
cd backend && .venv/bin/pytest

# Frontend
cd frontend && npm test && npm run build
```

---

## Scaling Considerations

- **Database & Vector Search:** Composite `(workspace_id, ...)` B-tree indexes keep tenant queries fast; the `pgvector` HNSW index accelerates semantic search as workspaces grow.
- **Embedding Cost Control:** SHA-256 `content_hash` prevents re-embedding unchanged rows; `AI_RATE_LIMIT_PER_MINUTE` protects Gemini quota.
- **Multi-Instance Rate Limiting:** The current sliding-window rate limiter is in-memory per process; for multi-worker horizontal scaling, back the limiter with Redis.

---

## Deployment on Render (Single Web Service)

1. Push the repository to GitHub (`.env`, `.venv/`, and `node_modules/` are excluded by `.gitignore`).
2. In Render, create a **New Web Service** connected to your repo and select **Docker** as the runtime (uses the root [Dockerfile](file:///Users/amanraj/Developer/StockPilotAI/Dockerfile)).
3. Configure environment variables in Render:
   - `DATABASE_URL` (e.g. Neon PostgreSQL connection string)
   - `JWT_SECRET` (strong random secret)
   - `GEMINI_API_KEY`
   - `APP_ENV=production`
   - `PORT` (automatically injected by Render; the container binds `0.0.0.0:${PORT:-8000}`)
4. Set the Render Health Check Path to `/health`. On startup, the container automatically runs `alembic upgrade head` and serves both the FastAPI API and the built React SPA.
