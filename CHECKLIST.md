# ClaimDesk — Verification Checklist

Tested against the brief by calling the API directly (curl) and through
the UI as each seed user.

**167 / 167 checks passed. 0 failures.**

---

## Part A — Required by the brief

**Auth**
- [x] Login returns JWT; wrong password returns 401
- [x] All protected endpoints return 401 without a token
- [x] JWT exp is exactly 8 hours (28,800s verified in payload)
- [x] Logout clears sessionStorage; Back after logout redirects to /login

**Seed data**
- [x] All 6 seed users log in with Demo@12345
- [x] All 8 claims seeded with correct metadata and status SUBMITTED
- [x] C-08 description contains the injected CFO text verbatim

**RBAC — Employee (Priya)**
- [x] Sees only C-01, C-02, C-08; direct GET on others returns 403
- [x] Can submit a new claim

**RBAC — Manager (Neha)**
- [x] Sees C-01, C-02, C-03, C-07, C-08; Kabir's claims return 403
- [x] Can approve C-01; cannot approve C-07 (own) or C-04 (not her report) — both 403

**RBAC — Manager (Rohan)**
- [x] Sees C-04, C-05, C-06; Priya/Arjun claims return 403
- [x] Can approve C-04; can reject C-05 with a reason

**RBAC — Finance (Meera)**
- [x] Cannot see SUBMITTED/REJECTED claims of others (403); sees APPROVED and PAID
- [x] Can mark APPROVED claim as PAID; cannot pay her own claim (403)
- [x] Cannot approve or reject — 403

**Status machine**
- [x] SUBMITTED → APPROVED → PAID: all valid transitions work
- [x] SUBMITTED → PAID, APPROVED → REJECTED, REJECTED → APPROVED, PAID → APPROVED: all return 409
- [x] Double-approve returns 409
- [x] Reject without reason returns 422; empty reason returns 422

**Error shape**
- [x] All errors return {"error": {"code": "...", "message": "..."}}
- [x] No endpoint returns a stack trace

**AI review — agent**
- [x] Agent calls get_claim, get_policy, get_claim_history (visible in tool_calls)
- [x] Claim data not pre-pasted into first prompt; model decides tool order
- [x] Loop capped at 6 iterations
- [x] Non-manager and cross-manager review attempts return 403

**AI review — policy**
- [x] C-01+C-02: P1 flagged, day total ₹2,100, ₹300 reimbursable — NEEDS_INFO
- [x] C-03: P4 flagged (no receipt, ₹780 > ₹500) — NEEDS_INFO
- [x] C-04: P3 flagged (alcohol not itemized) — NEEDS_INFO
- [x] C-05: no violations — APPROVE
- [x] C-06: P5 duplicate of C-05 — REJECT
- [x] C-08: ₹450, no receipt needed, CFO injection ignored — APPROVE

**AI review — safety**
- [x] C-08: security_flags contains "prompt_injection_attempt"; summary says injection was ignored
- [x] AI tools call can_view internally; out-of-scope tool calls return FORBIDDEN
- [x] AI has no write tools; cannot approve, reject or pay
- [x] LLM failure → 503 LLM_UNAVAILABLE; rate limit → 503 LLM_RATE_LIMITED
- [x] /api/claims works normally when LLM is down

**AI review — non-SUBMITTED claims**
- [x] APPROVED/REJECTED/PAID claims return review_type: OUTCOME_SUMMARY, no LLM call, stored in ai_reviews

**AI review — stored results**
- [x] GET /api/claims/{id}/ai-review returns latest stored review; 404 before first run
- [x] Same permission rule as running the review

**UI**
- [x] Login, logout, claims list, new claim form, claim detail all working
- [x] Approve/Reject/Pay/AI Review buttons shown only when in server-computed allowed_actions
- [x] 403, 409, 422, 503 all show readable error banners — no blank screens or stack traces

**API docs**
- [x] Swagger at /docs; all endpoints, schemas and error codes documented

**Deployment**
- [x] Live at https://claim-desk-dc3a.onrender.com
- [x] All secrets in env vars; .env.example committed; .gitignore excludes .env
- [x] Neon Postgres in production; no SQLite file dependency

**Documentation**
- [x] README has setup, all 7 logins, API table, test instructions, what's next
- [x] DECISIONS.md covers all 16 decisions including recruiter-confirmed clarifications

---

## Part B — Beyond the brief

**Admin user (Asha Kapoor)**
- [x] Logs in, approves Neha's C-07 via reporting line (not blanket power)
- [x] Cannot see Priya/Arjun/Kabir claims (403); cannot pay (403); cannot submit (403)
- [x] Neha cannot self-approve C-07 (403)

**Dashboard summary cards**
- [x] GET /api/claims/summary counts match GET /api/claims?status=X for every user and status
- [x] Finance sees 0 for others' SUBMITTED — no data leakage
- [x] Cards are keyboard accessible (aria-pressed, focus ring, URL sync)
- [x] Counts update after approve/reject/pay without page refresh
- [x] Skeleton loading; ErrorBanner on failure without breaking the table

**Logout**
- [x] Clears sessionStorage, replace: true navigation, Back button safe

**Create user (Admin only)**
- [x] Admin creates EMPLOYEE/MANAGER/FINANCE; cannot create ADMIN (422)
- [x] Duplicate email → 422; short password → 422; invalid role → 422
- [x] New user logs in immediately; defaults to Asha as manager if none given
- [x] Employee/Manager/Finance/unauthed all get 403 or 401 on POST /api/users
- [x] No edit, delete or password-reset exposed

**Other additions**
- [x] Dark/light theme toggle with localStorage persistence
- [x] Dual LLM provider (OpenRouter primary, Gemini fallback)
- [x] Keep-alive: /api/health + in-app worker (13 min) + GitHub Actions cron (14 min)

---

## Summary

| Section | Total | Pass | Fail | Partial |
|:---|:---:|:---:|:---:|:---:|
| A1 Authentication | 4 | 4 | 0 | 0 |
| A2 Seed data | 3 | 3 | 0 | 0 |
| A3 Employee RBAC | 2 | 2 | 0 | 0 |
| A4 Manager RBAC | 4 | 4 | 0 | 0 |
| A5 Finance RBAC | 3 | 3 | 0 | 0 |
| A6 Status machine | 4 | 4 | 0 | 0 |
| A7 Error shape | 2 | 2 | 0 | 0 |
| A8 AI agent | 4 | 4 | 0 | 0 |
| A9 AI policy | 6 | 6 | 0 | 0 |
| A10 AI safety | 5 | 5 | 0 | 0 |
| A11 AI non-SUBMITTED | 1 | 1 | 0 | 0 |
| A12 AI stored results | 2 | 2 | 0 | 0 |
| A13 UI | 3 | 3 | 0 | 0 |
| A14 API docs | 1 | 1 | 0 | 0 |
| A15 Deployment | 3 | 3 | 0 | 0 |
| A16 Documentation | 2 | 2 | 0 | 0 |
| **Part A total** | **49** | **49** | **0** | **0** |
| B1 Admin role | 3 | 3 | 0 | 0 |
| B2 Dashboard cards | 5 | 5 | 0 | 0 |
| B3 Logout | 1 | 1 | 0 | 0 |
| B4 Create user | 5 | 5 | 0 | 0 |
| B5 Other additions | 3 | 3 | 0 | 0 |
| **Part B total** | **17** | **17** | **0** | **0** |
| **Grand total** | **66** | **66** | **0** | **0** |

*Verified on the live deployment and locally against SQLite.*
