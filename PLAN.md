# ClaimDesk — Implementation Plan

ClaimDesk is a production-grade, take-home case study for a Junior Forward Deployed Engineer role. It implements a secure, role-based expense-claims web application with an agentic AI review assistant powered by Gemini function calling.

---

## 1. System Architecture

```
+-----------------------------------------------------------------------+
|                             Client Layer                              |
|   React + Vite SPA (SPA routing, pure CSS, plain fetch HTTP client)   |
|   Served statically by FastAPI at `/` in production                   |
+-----------------------------------+-----------------------------------+
                                    | HTTP / JSON (Bearer JWT)
                                    v
+-----------------------------------------------------------------------+
|                          FastAPI API Layer                            |
|  Prefix: `/api`                                                       |
|  - Routers: `/auth`, `/claims`, `/claims/{id}/ai-review`              |
|  - Unified JSON Error Handling (401, 403, 404, 409, 422, 500, 503)    |
+-----------------------------------+-----------------------------------+
        |                           |                           |
        v                           v                           v
+------------------+    +----------------------+    +--------------------+
|  Permissions &   |    |  Services & Domain   |    | Agentic AI Review  |
|  State Machine   |    |  SQLAlchemy 2.x ORM  |    | Gemini Function    |
|  Pure predicates |    |  PostgreSQL / SQLite |    | Calling Loop       |
|  Strict ordering |    |  Atomic Transactions |    | Read-only tools    |
+------------------+    +----------------------+    +--------------------+
```

### Key Architectural Tenets
1. **Server-Enforced RBAC & Single Source of Truth**: All permissions are computed on the server in `app/permissions.py`. The frontend never derives permissions; it only renders buttons present in `allowed_actions`.
2. **Explicit Action Check Hierarchy**: Auth (401) -> Resource Existence (404) -> User Authorization (403) -> Body Validation (422) -> State Machine Transition (409).
3. **Agentic AI Review with Strict Boundaries**: The AI assistant uses dynamic function calling (`get_claim`, `get_policy`, `get_claim_history`), has no write actions, treats user input as untrusted data (`*_untrusted`), and is hard-capped at 6 iterations.

---

## 2. Repository Layout

```
claimdesk/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py             # FastAPI entrypoint, static mounting, CORS, error handler registration
│   │   ├── config.py           # Pydantic Settings (DATABASE_URL, JWT_SECRET, GEMINI_API_KEY, etc.)
│   │   ├── db.py               # SQLAlchemy engine and session dependency
│   │   ├── models.py           # SQLAlchemy User, Claim, AIReview models
│   │   ├── schemas.py          # Pydantic v2 schemas for requests and responses
│   │   ├── auth.py             # Password hashing (bcrypt) and JWT encode/decode
│   │   ├── permissions.py      # Pure RBAC predicates: can_view, can_decide, can_pay, visible_claims_query
│   │   ├── state_machine.py    # Claim state transitions and transition validation
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   └── claims.py       # Claim creation, state updates, allowed actions computation
│   │   ├── routers/
│   │   │   ├── __init__.py
│   │   │   ├── auth.py         # /api/auth/login, /api/auth/me
│   │   │   ├── claims.py       # /api/claims CRUD and state action endpoints
│   │   │   └── ai_review.py    # /api/claims/{id}/ai-review (POST & GET)
│   │   ├── ai/
│   │   │   ├── __init__.py
│   │   │   ├── agent.py        # Gemini tool-calling loop (max 6 iterations, structured output)
│   │   │   ├── tools.py        # get_claim, get_policy, get_claim_history (RBAC-enforced)
│   │   │   ├── prompts.py      # System prompt, safety rules, prompt-injection defense
│   │   │   └── policy.py       # Company reimbursement policies (P1-P5) & clarifications
│   │   ├── errors.py           # Custom exception classes and global error handlers
│   │   └── seed.py             # Idempotent database seeder (7 users, 8 claims)
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── conftest.py         # SQLite test DB fixtures, test clients, auth helper tokens
│   │   ├── test_auth.py        # Login, token validation, 401 handling
│   │   ├── test_permissions.py # Access control matrix (Employee, Manager, Finance, Admin)
│   │   ├── test_state_machine.py # Valid and invalid status transitions (409)
│   │   ├── test_claims_api.py  # End-to-end claim endpoints, ordering of checks (401/404/403/422/409)
│   │   └── test_ai_review.py   # AI review loop, tool permissions, mock LLM, outcome summary
│   └── requirements.txt
├── frontend/
│   ├── index.html
│   ├── package.json
│   ├── vite.config.js
│   └── src/
│       ├── main.jsx
│       ├── App.jsx
│       ├── api.js              # Fetch wrapper handling Bearer token and JSON errors
│       ├── components/
│       │   ├── Navbar.jsx
│       │   ├── ErrorBanner.jsx # Error code to friendly message mapper
│       │   ├── StatusBadge.jsx
│       │   └── AIReviewPanel.jsx # Recommendation badge, violations, security flags, tool trace
│       ├── pages/
│       │   ├── LoginPage.jsx
│       │   ├── ClaimsListPage.jsx
│       │   ├── NewClaimPage.jsx
│       │   └── ClaimDetailPage.jsx
│       └── styles.css          # Plain, clear CSS styling
├── README.md
├── DECISIONS.md
├── PLAN.md
├── render.yaml
├── .env.example
└── .gitignore
```

---

## 3. Implementation Phases (Section 12)

### Phase 1: Scaffold, Config, DB Models, Seed, Auth & Error Handling
- Create directory structure and dependencies.
- Define `config.py` with environment variables (`DATABASE_URL`, `JWT_SECRET`, `GEMINI_API_KEY`, `GEMINI_MODEL`, `SEED_ON_STARTUP`).
- Define `db.py` session management.
- Define `models.py` (`User`, `Claim`, `AIReview`).
- Define unified error response structure in `errors.py` (`{"error": {"code": "...", "message": "...", "details": ...}}`).
- Define `auth.py` (bcrypt hashing, JWT creation/verification, FastAPI `get_current_user` dependency).
- Define `seed.py` with the 7 users and 8 seed claims.
- Create `/api/auth/login` and `/api/auth/me`.
- Write tests in `test_auth.py` and verify.

### Phase 2: Permissions, State Machine, Claims Endpoints & Allowed Actions
- Implement pure permission predicates in `permissions.py`:
  - `can_view(user, claim)`
  - `can_decide(user, claim)`
  - `can_pay(user, claim)`
  - `can_ai_review(user, claim)`
  - `visible_claims_query(user)`
- Implement `state_machine.py`:
  - Valid transitions: `SUBMITTED -> APPROVED`, `SUBMITTED -> REJECTED`, `APPROVED -> PAID`.
  - Disallow all other transitions with 409.
- Implement `services/claims.py` for computing `allowed_actions`.
- Implement `routers/claims.py` (`POST /api/claims`, `GET /api/claims`, `GET /api/claims/{id}`, `POST /approve`, `POST /reject`, `POST /pay`).
- Enforce strict check order: 401 -> 404 -> 403 -> 422 -> 409.
- Write tests in `test_permissions.py`, `test_state_machine.py`, `test_claims_api.py` and verify.

### Phase 3: AI Agent, Tools, Prompts, Review Endpoints & Mock Tests
- Define `ai/policy.py` containing P1 to P5 rules and official clarifications.
- Define `ai/tools.py` with RBAC enforcement using `current_user`:
  - `get_claim(claim_id)`
  - `get_policy()`
  - `get_claim_history(employee_id)`
  - Untrusted data masking (`description_untrusted`, `merchant_untrusted`).
- Define `ai/prompts.py` with system instructions, anti-injection guidelines, and citation rules.
- Define `ai/agent.py` implementing the Gemini function-calling loop (max 6 iterations, JSON validation, retry on schema mismatch, timeout handling).
- Non-SUBMITTED short-circuit returning `OUTCOME_SUMMARY` without calling LLM.
- Implement `POST /api/claims/{id}/ai-review` and `GET /api/claims/{id}/ai-review`.
- Write comprehensive tests in `test_ai_review.py` mocking Gemini responses and verify.

### Phase 4: React UI & Error Handling
- Set up Vite + React + React Router in `frontend/`.
- Implement `api.js` client with automatic auth header and error normalization.
- Build pages:
  - `LoginPage`: demo user selector for quick testing + manual email/password.
  - `ClaimsListPage`: status filter dropdown, claims table showing display ref `C-XX`, amount in INR, owner name, status badge, expense date.
  - `NewClaimPage`: validated claim creation form.
  - `ClaimDetailPage`: all claim details, dynamic action buttons based strictly on `allowed_actions`, and `AIReviewPanel`.
- Implement `ErrorBanner` component handling 401, 403, 409, 422, 503 cleanly.
- Verify production build with Vite (`npm run build`) and FastAPI static file serving.

### Phase 5: Documentation, Deployment Config & Final Verification
- Document all architectural choices in `DECISIONS.md`.
- Produce comprehensive `README.md` (overview, 5-line architecture, local setup, seed credentials table, Render + Neon deployment, API docs, testing, and future improvements).
- Create `render.yaml` and `.env.example`.
- Run complete test suite and verify 100% test pass rate.
- Perform security check: verify no secrets, keys, or build artifacts committed.
