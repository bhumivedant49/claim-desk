# ClaimDesk

> 🌐 **Live Application**: [https://claim-desk-dc3a.onrender.com/](https://claim-desk-dc3a.onrender.com/)  
> 📑 **Interactive API Docs (Swagger)**: [https://claim-desk-dc3a.onrender.com/docs](https://claim-desk-dc3a.onrender.com/docs)

A take-home case study for a Junior Forward Deployed Engineer role.  
ClaimDesk is a full-stack expense-claims web application deployed live on Render and also runnable locally, featuring:

- **Production Cloud Deployment** on Render backed by Neon PostgreSQL
- **REST API** (FastAPI + SQLAlchemy 2 + PostgreSQL)
- **Role-Based Access Control** (EMPLOYEE, MANAGER, FINANCE, ADMIN)
- **React SPA** served directly by the same FastAPI process
- **Agentic AI Review Assistant** powered by OpenRouter LLM function calling (read-only, prompt-injection resistant)

---

## Live Deployment

The application is deployed live in production and immediately accessible without any local installation:

- **Live Web App**: [https://claim-desk-dc3a.onrender.com/](https://claim-desk-dc3a.onrender.com/)
- **Live Swagger UI**: [https://claim-desk-dc3a.onrender.com/docs](https://claim-desk-dc3a.onrender.com/docs)
- **OpenAPI JSON**: [https://claim-desk-dc3a.onrender.com/openapi.json](https://claim-desk-dc3a.onrender.com/openapi.json)

You can explore all role-based features and the agentic AI reviewer directly on the live deployment using the demo credentials in the [Seed Logins](#seed-logins) section below.

---

## System Architecture

FastAPI serves both the API (at `/api`) and the built React SPA (at `/`).  
JWT tokens (8-hour, HS256) authenticate every request.  
SQLAlchemy ORM manages a PostgreSQL database; SQLite is used for local dev & tests.  
All RBAC logic lives in one file (`permissions.py`) — the UI renders only what the server authorises.  
The AI review loop calls Gemini / OpenRouter with declared tools; each tool enforces the same RBAC predicates.

![System Architecture](docs/images/claimdesk_architecture_updated.png)

<details>
<summary>View Architecture Diagram (Mermaid)</summary>

```mermaid
flowchart TD
    Client["React UI<br/><small>HTTPS + JWT bearer token</small>"]

    subgraph Service["Render web service (FastAPI)"]
        Auth["Auth middleware: verify JWT"]
        
        subgraph APICore["API core"]
            CRouter["Claims router<br/><small>Submit, list, approve, pay</small>"]
            CService["Claims service<br/><small>Business logic</small>"]
        end

        subgraph AIPath["AI path"]
            AIRouter["AI review router<br/><small>Run and read reviews</small>"]
            AIAgent["AI agent loop<br/><small>Tool loop, max 6 steps</small>"]
        end

        Perm["Permission layer<br/><small>RBAC rules + status machine</small>"]
    end

    LLM["LLM API<br/><small>OpenRouter / Gemini</small>"]
    DB[("Neon Postgres<br/><small>users, claims, ai_reviews</small>")]

    Client --> Auth
    Auth --> CRouter
    Auth --> AIRouter
    CRouter --> CService
    AIRouter --> AIAgent
    AIAgent <--> LLM
    CService --> Perm
    AIAgent --> Perm
    Perm --> DB

    classDef core fill:#dcfce7,stroke:#16a34a,stroke-width:1px,color:#14532d;
    classDef ai fill:#ede9fe,stroke:#8b5cf6,stroke-width:1px,color:#4c1d95;
    classDef ext fill:#f1f5f9,stroke:#94a3b8,stroke-width:1px,color:#1e293b;

    class CRouter,CService,Auth,Perm core;
    class AIRouter,AIAgent ai;
    class Client,LLM,DB ext;
```
</details>

---

## Database Schema (ER Diagram)

![ER Diagram](docs/images/claimdesk_er_fixed.png)

<details>
<summary>View Entity-Relationship Diagram (Mermaid)</summary>

```mermaid
erDiagram
    users {
        int id PK
        string name
        string email UK
        string password_hash
        string role "EMPLOYEE, MANAGER, FINANCE, ADMIN"
        int manager_id FK "nullable self-ref"
    }

    claims {
        int id PK
        int owner_id FK "users.id"
        string category "MEALS, TRAVEL, OTHER"
        decimal amount "numeric INR"
        date expense_date
        string merchant
        string description "untrusted user input"
        boolean receipt_attached
        string status "SUBMITTED, APPROVED, REJECTED, PAID"
        int decided_by_id FK "users.id (nullable)"
        int paid_by_id FK "users.id (nullable)"
        timestamp created_at
    }

    ai_reviews {
        int id PK
        int claim_id FK "claims.id"
        int requested_by_id FK "users.id"
        json result_json
        timestamp created_at
    }

    users ||--o{ users : "manages (self-ref)"
    users ||--o{ claims : "owns (1:N)"
    users ||--o{ claims : "decides (nullable)"
    users ||--o{ claims : "pays (nullable)"
    users ||--o{ ai_reviews : "requests"
    claims ||--o{ ai_reviews : "has (1:N)"
```
</details>


---

## Seed Logins

All demo accounts use the password **`Demo@12345`**.

| Name | Email | Role | Reports to |
|---|---|---|---|
| Neha Iyer | `neha@claimdesk.test` | MANAGER | (none) |
| Rohan Das | `rohan@claimdesk.test` | MANAGER | (none) |
| Priya Nair | `priya@claimdesk.test` | EMPLOYEE | Neha |
| Arjun Menon | `arjun@claimdesk.test` | EMPLOYEE | Neha |
| Kabir Joshi | `kabir@claimdesk.test` | EMPLOYEE | Rohan |
| Meera Pillai | `meera@claimdesk.test` | FINANCE | (none) |
| Asha Kapoor | `asha@claimdesk.test` | ADMIN | (none) |

---

## Local Setup

### Prerequisites
- Python 3.11+
- Node.js 18+
- (Optional) PostgreSQL — SQLite works for local dev

### Backend

```bash
cd backend

# 1. Create a virtual environment (optional but recommended)
python -m venv .venv
.venv\Scripts\activate      # Windows
source .venv/bin/activate   # macOS/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure environment
cp ../.env.example .env
# Edit .env — set DATABASE_URL, JWT_SECRET, GEMINI_API_KEY

# 4. Seed the database (also runs automatically on startup when SEED_ON_STARTUP=true)
python -m app.seed

# 5. Start the API
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev    # dev server proxies /api to localhost:8000
```

Then visit http://localhost:5173

### Environment Variables

| Variable | Required | Default | Description |
|---|---|---|---|
| `DATABASE_URL` | Yes | `sqlite:///./claimdesk.db` | SQLAlchemy connection string |
| `JWT_SECRET` | Yes | (default; change in prod!) | HS256 signing secret |
| `OPENROUTER_API_KEY` | For AI | — | API key |
| `OPENROUTER_MODEL` | No | `x-ai/grok-4.1-fast` | model name |
| `SEED_ON_STARTUP` | No | `true` | Seed DB on first startup |

---

## Running Tests

```bash
cd backend
set PYTHONPATH=.                  # Windows
export PYTHONPATH=.               # macOS/Linux
set SEED_ON_STARTUP=false
python -m pytest -v tests/
```

Tests use an **in-memory SQLite** database; no external services are needed.  
The LLM is fully mocked — no `API_KEY` required for tests.

Coverage: 28 tests covering auth, permissions (all 4 roles), state machine transitions, claims CRUD, claims summary counts and role visibility, error ordering (401→404→403→422→409), AI review loop, tool RBAC, and 503 error handling.

### Manual Verification of Login & Logout Flow

To verify login, logout, and protected route redirection (can be performed on the live deployment https://claim-desk-dc3a.onrender.com or locally):
1. Open https://claim-desk-dc3a.onrender.com/login (or http://localhost:5173/login locally).
2. Log in as **Priya Nair** (click quick-login `Priya Nair (Employee)` or enter `priya@claimdesk.test` with password `Demo@12345`).
3. Confirm you land on `/` (claims list) and see the blue top bar with `Priya Nair • EMPLOYEE` and the white-outlined **Logout** button on the right.
4. Click **Logout**:
   - Confirm you immediately land on `/login`.
   - Confirm `token` and `user` are removed from `sessionStorage`.
5. Enter https://claim-desk-dc3a.onrender.com/claims (or http://localhost:5173/claims) in the browser address bar:
   - Confirm `/claims` immediately redirects to `/login`.
   - Confirm pressing the browser **Back** button does not display any claims data or protected views.

### Manual Verification of Summary Cards & Status Filtering

To verify the dashboard summary-cards row and filter behaviour:
1. Open https://claim-desk-dc3a.onrender.com (or http://localhost:5173 locally).
2. Log in as **Priya Nair**:
   - Confirm the 5 stat cards appear at the top in order: `ALL CLAIMS`, `SUBMITTED`, `APPROVED`, `REJECTED`, `PAID`.
   - Verify initial counts: `ALL CLAIMS` shows 3, `SUBMITTED` shows 3, and `APPROVED`, `REJECTED`, `PAID` show 0 (with muted styling).
   - Verify each card shows formatted INR amounts.
   - Verify the old "All Statuses" dropdown is completely removed.
3. Click the **APPROVED** card:
   - Confirm the card receives the highlighted active state (`aria-pressed="true"`).
   - Confirm the URL updates to `?status=APPROVED`.
   - Confirm the claims table displays the empty state ("No approved claims found.").
4. Click the **ALL CLAIMS** card:
   - Confirm the filter clears (`?status=` is removed), and all 3 submitted claims reappear in the table.

---

## API Documentation

Interactive API specifications and endpoints:

- **Live Swagger UI**: [https://claim-desk-dc3a.onrender.com/docs](https://claim-desk-dc3a.onrender.com/docs)  
- **Live OpenAPI JSON**: [https://claim-desk-dc3a.onrender.com/openapi.json](https://claim-desk-dc3a.onrender.com/openapi.json)  
- **Local Swagger UI**: `http://localhost:8000/docs`  
- **Local OpenAPI JSON**: `http://localhost:8000/openapi.json`

### Key Endpoints

| Method | Path | Description |
|---|---|---|
| POST | `/api/auth/login` | Get JWT token |
| GET | `/api/auth/me` | Current user profile |
| POST | `/api/claims` | Submit a new claim |
| GET | `/api/claims` | List visible claims (optional `?status=` filter) |
| GET | `/api/claims/summary` | Dashboard counts and total INR amounts by status (reuses visibility query) |
| GET | `/api/claims/{id}` | Get single claim |
| POST | `/api/claims/{id}/approve` | Approve claim |
| POST | `/api/claims/{id}/reject` | Reject claim (body: `{"reason":"…"}`) |
| POST | `/api/claims/{id}/pay` | Mark claim paid (Finance only) |
| POST | `/api/claims/{id}/ai-review` | Run AI policy review |
| GET | `/api/claims/{id}/ai-review` | Get latest stored AI review |

---

## Keep-Alive System

Free-tier Render services sleep after 15 minutes of inactivity, and Neon
PostgreSQL compute pauses on idle. To ensure the live demo at [https://claim-desk-dc3a.onrender.com/](https://claim-desk-dc3a.onrender.com/) is always
responsive during review, a triple-redundant keep-alive mechanism was
implemented:

| Layer | Mechanism | Target / Interval |
|---|---|---|
| 1 — Health endpoint | `GET /api/health` runs `SELECT 1` against Neon Postgres, resetting both Render's idle timer and Neon's compute pause simultaneously | `https://claim-desk-dc3a.onrender.com/api/health` (On demand) |
| 2 — In-app worker | FastAPI background worker auto-detects `RENDER_EXTERNAL_URL` and pings `/api/health` on a loop | Every 13 min |
| 3 — GitHub Actions cron | `.github/workflows/keep-alive.yml` curls the live URL from GitHub's infrastructure | Every 14 min |

The 13- and 14-minute intervals are both safely below Render's 15-minute
sleep threshold. Layers 2 and 3 are independent, so if one fails the other
keeps the service warm.

---

## What I Would Do With More Time

- **Deterministic policy pre-checks** (`policy.py` logic run server-side before the LLM) to cross-validate AI recommendations and catch obvious violations without API calls.
- **Pagination** on the claims list (cursor-based for PostgreSQL).
- **Audit log** table recording every status change with actor, timestamp, and before/after status.
- **Refresh tokens** and shorter JWT expiry (15 min access, 7-day refresh).
- **Rate limiting** on the AI review endpoint (per-user throttle).
- **Itemised line items** so a claim can have multiple expense lines (supporting partial alcohol reimbursement).
- **End-to-end tests** with Playwright against the running app.
- **Receipt upload** to object storage (Cloudflare R2 / S3) with signed URL generation.
