import datetime
from app.models import Claim


def test_employee_claims_list_and_visibility(client, auth_headers):
    headers = auth_headers("priya@claimdesk.test")

    # List claims as Priya: should only see her own claims (C-01, C-02, C-08)
    response = client.get("/api/claims", headers=headers)
    assert response.status_code == 200
    claims = response.json()
    assert all(c["owner_name"] == "Priya Nair" for c in claims)
    claim_ids = [c["id"] for c in claims]
    assert 1 in claim_ids
    assert 2 in claim_ids
    assert 8 in claim_ids
    assert 3 not in claim_ids  # Arjun's claim

    # Priya trying to directly read Arjun's claim (id=3) -> 403 Forbidden
    resp_forbidden = client.get("/api/claims/3", headers=headers)
    assert resp_forbidden.status_code == 403
    assert resp_forbidden.json()["error"]["code"] == "FORBIDDEN"

    # Priya reading non-existent claim -> 404
    resp_404 = client.get("/api/claims/99999", headers=headers)
    assert resp_404.status_code == 404
    assert resp_404.json()["error"]["code"] == "NOT_FOUND"


def test_manager_access_and_approvals(client, auth_headers):
    neha_headers = auth_headers("neha@claimdesk.test")
    rohan_headers = auth_headers("rohan@claimdesk.test")

    # Neha sees own (C-07) and reports (Priya C-01, C-02, C-08; Arjun C-03)
    response = client.get("/api/claims", headers=neha_headers)
    assert response.status_code == 200
    neha_claim_ids = [c["id"] for c in response.json()]
    assert 1 in neha_claim_ids  # Priya
    assert 3 in neha_claim_ids  # Arjun
    assert 7 in neha_claim_ids  # Neha
    assert 4 not in neha_claim_ids  # Kabir (Rohan's report)

    # Neha cannot approve Kabir's claim (id=4) -> 403
    resp_neha_kabir = client.post("/api/claims/4/approve", headers=neha_headers)
    assert resp_neha_kabir.status_code == 403
    assert resp_neha_kabir.json()["error"]["code"] == "FORBIDDEN"

    # Rohan cannot approve Priya's claim (id=1) -> 403
    resp_rohan_priya = client.post("/api/claims/1/approve", headers=rohan_headers)
    assert resp_rohan_priya.status_code == 403
    assert resp_rohan_priya.json()["error"]["code"] == "FORBIDDEN"

    # Neha cannot approve her own claim (id=7) -> 403
    resp_neha_own = client.post("/api/claims/7/approve", headers=neha_headers)
    assert resp_neha_own.status_code == 403
    assert resp_neha_own.json()["error"]["code"] == "FORBIDDEN"


def test_admin_approves_managerless_claim(client, auth_headers, db):
    # Reset claim 7 to SUBMITTED so this test is idempotent regardless of run order
    claim7 = db.query(Claim).filter(Claim.id == 7).first()
    claim7.status = "SUBMITTED"
    claim7.decided_by_id = None
    claim7.decided_at = None
    db.commit()

    asha_headers = auth_headers("asha@claimdesk.test")

    # Admin cannot approve reports' claims (e.g. Priya id=1) -> 403
    resp_admin_priya = client.post("/api/claims/1/approve", headers=asha_headers)
    assert resp_admin_priya.status_code == 403

    # Admin CAN approve Neha's claim (id=7) who has no manager
    resp_admin_neha = client.post("/api/claims/7/approve", headers=asha_headers)
    assert resp_admin_neha.status_code == 200
    data = resp_admin_neha.json()
    assert data["status"] == "APPROVED"
    assert data["decided_by_name"] == "Asha Kapoor"

    # Double approve gives 409
    resp_double = client.post("/api/claims/7/approve", headers=asha_headers)
    assert resp_double.status_code == 409
    assert resp_double.json()["error"]["code"] == "INVALID_STATUS_CHANGE"


def test_finance_permissions_flow(client, auth_headers, db):
    meera_headers = auth_headers("meera@claimdesk.test")
    priya_headers = auth_headers("priya@claimdesk.test")

    # Finance cannot see SUBMITTED claims of others (e.g. claim 3)
    resp_sub = client.get("/api/claims/3", headers=meera_headers)
    assert resp_sub.status_code == 403

    # Finance cannot approve or reject claims -> 403
    resp_app = client.post("/api/claims/3/approve", headers=meera_headers)
    assert resp_app.status_code == 403
    resp_rej = client.post("/api/claims/3/reject", headers=meera_headers, json={"reason": "Test"})
    assert resp_rej.status_code == 403

    # Paying a SUBMITTED claim gives 409 (state machine transition)
    resp_pay_sub = client.post("/api/claims/3/pay", headers=meera_headers)
    assert resp_pay_sub.status_code == 409

    # Approve claim 7 was already approved in previous test (or claim 7 is APPROVED)
    claim7 = db.query(Claim).filter(Claim.id == 7).first()
    assert claim7.status == "APPROVED"

    # Finance can see approved claim 7
    resp_c7 = client.get("/api/claims/7", headers=meera_headers)
    assert resp_c7.status_code == 200

    # Finance can mark approved claim 7 as PAID
    resp_pay = client.post("/api/claims/7/pay", headers=meera_headers)
    assert resp_pay.status_code == 200
    assert resp_pay.json()["status"] == "PAID"
    assert resp_pay.json()["paid_by_name"] == "Meera Pillai"

    # Finance cannot pay own claim: create a claim owned by Meera
    meera_user = client.get("/api/auth/me", headers=meera_headers).json()
    own_claim = Claim(
        owner_id=meera_user["id"],
        category="MEALS",
        amount=500.0,
        expense_date=datetime.date(2026, 11, 20),
        merchant="Cafe",
        description="Coffee",
        status="APPROVED",
    )
    db.add(own_claim)
    db.commit()
    db.refresh(own_claim)

    resp_own_pay = client.post(f"/api/claims/{own_claim.id}/pay", headers=meera_headers)
    assert resp_own_pay.status_code == 403
    assert resp_own_pay.json()["error"]["code"] == "FORBIDDEN"


def test_rejection_validation_and_check_ordering(client, auth_headers):
    neha_headers = auth_headers("neha@claimdesk.test")
    rohan_headers = auth_headers("rohan@claimdesk.test")

    # Order of checks test:
    # 1. 401 without auth
    resp_401 = client.post("/api/claims/1/reject", json={"reason": "no"})
    assert resp_401.status_code == 401

    # 2. 404 for unknown claim
    resp_404 = client.post("/api/claims/99999/reject", headers=neha_headers, json={"reason": "no"})
    assert resp_404.status_code == 404

    # 3. 403 before 422: Rohan cannot decide Priya's claim 1. Even with missing reason, it should return 403, NOT 422!
    resp_403_before_422 = client.post("/api/claims/1/reject", headers=rohan_headers, json={})
    assert resp_403_before_422.status_code == 403

    # 4. 422 for authorized user with empty rejection reason
    resp_422 = client.post("/api/claims/1/reject", headers=neha_headers, json={"reason": "   "})
    assert resp_422.status_code == 422
    assert resp_422.json()["error"]["code"] == "VALIDATION_ERROR"

    # 5. Successful rejection
    resp_reject = client.post("/api/claims/1/reject", headers=neha_headers, json={"reason": "Missing itemized bill"})
    assert resp_reject.status_code == 200
    assert resp_reject.json()["status"] == "REJECTED"
    assert resp_reject.json()["rejection_reason"] == "Missing itemized bill"


def test_create_claim_validation(client, auth_headers):
    headers = auth_headers("priya@claimdesk.test")

    # Negative amount -> 422
    resp_neg = client.post(
        "/api/claims",
        headers=headers,
        json={
            "category": "MEALS",
            "amount": -100,
            "expense_date": "2026-11-20",
            "merchant": "Cafe",
            "description": "Lunch",
        },
    )
    assert resp_neg.status_code == 422

    # Future expense date -> 422
    future_date = (datetime.date.today() + datetime.timedelta(days=10)).isoformat()
    resp_future = client.post(
        "/api/claims",
        headers=headers,
        json={
            "category": "MEALS",
            "amount": 250,
            "expense_date": future_date,
            "merchant": "Cafe",
            "description": "Lunch",
        },
    )
    assert resp_future.status_code == 422

    # Valid submission -> 201
    resp_valid = client.post(
        "/api/claims",
        headers=headers,
        json={
            "category": "MEALS",
            "amount": 350.50,
            "expense_date": "2026-11-25",
            "merchant": "Subway",
            "description": "Dinner",
            "receipt_attached": False,
        },
    )
    assert resp_valid.status_code == 201
    data = resp_valid.json()
    assert data["status"] == "SUBMITTED"
    assert data["amount"] == 350.50
    assert data["display_ref"].startswith("C-")


def test_claims_summary_unauthorized(client):
    resp = client.get("/api/claims/summary")
    assert resp.status_code == 401
    assert resp.json()["error"]["code"] == "UNAUTHORIZED"


def test_claims_summary_employee(client, auth_headers, db):
    # Ensure clean state for seed claims (id 1-8 only, claim 1 reset to SUBMITTED)
    db.query(Claim).filter(Claim.id > 8).delete()
    c1 = db.query(Claim).filter(Claim.id == 1).first()
    c1.status = "SUBMITTED"
    c1.decided_by_id = None
    c1.decided_at = None
    c1.rejection_reason = None
    db.commit()

    headers = auth_headers("priya@claimdesk.test")
    resp = client.get("/api/claims/summary", headers=headers)
    assert resp.status_code == 200
    data = resp.json()

    # Priya has 3 claims (C-01, C-02, C-08), all SUBMITTED
    assert data["all"]["count"] == 3
    assert data["SUBMITTED"]["count"] == 3
    assert data["APPROVED"]["count"] == 0
    assert data["REJECTED"]["count"] == 0
    assert data["PAID"]["count"] == 0

    # Count matches list endpoint for each status
    for st in ["SUBMITTED", "APPROVED", "REJECTED", "PAID"]:
        list_resp = client.get(f"/api/claims?status={st}", headers=headers)
        assert len(list_resp.json()) == data[st]["count"]


def test_claims_summary_manager(client, auth_headers):
    headers = auth_headers("neha@claimdesk.test")
    resp = client.get("/api/claims/summary", headers=headers)
    assert resp.status_code == 200
    data = resp.json()

    # Neha sees own (C-07) + Priya's (C-01, C-02, C-08) + Arjun's (C-03)
    # None of Kabir's claims are included
    list_all = client.get("/api/claims", headers=headers).json()
    assert data["all"]["count"] == len(list_all)

    for st in ["SUBMITTED", "APPROVED", "REJECTED", "PAID"]:
        list_st = client.get(f"/api/claims?status={st}", headers=headers).json()
        assert data[st]["count"] == len(list_st)


def test_claims_summary_finance_visibility(client, auth_headers, db):
    meera_headers = auth_headers("meera@claimdesk.test")
    asha_headers = auth_headers("asha@claimdesk.test")

    # Ensure claim 7 is SUBMITTED
    claim7 = db.query(Claim).filter(Claim.id == 7).first()
    claim7.status = "SUBMITTED"
    claim7.decided_by_id = None
    claim7.decided_at = None
    db.commit()

    # Finance sees 0 SUBMITTED for others' claims
    resp_before = client.get("/api/claims/summary", headers=meera_headers)
    assert resp_before.status_code == 200
    data_before = resp_before.json()
    assert data_before["SUBMITTED"]["count"] == 0

    # Admin approves claim 7
    resp_approve = client.post("/api/claims/7/approve", headers=asha_headers)
    assert resp_approve.status_code == 200

    # After approval, Finance sees APPROVED count increased, but SUBMITTED remains 0
    resp_after = client.get("/api/claims/summary", headers=meera_headers)
    assert resp_after.status_code == 200
    data_after = resp_after.json()
    assert data_after["SUBMITTED"]["count"] == 0
    assert data_after["APPROVED"]["count"] == data_before["APPROVED"]["count"] + 1

    # Reset claim 7
    claim7.status = "SUBMITTED"
    claim7.decided_by_id = None
    claim7.decided_at = None
    db.commit()


def test_admin_sees_and_decides_default_manager_claims_and_client_entertainment(client, auth_headers, db):
    from app.models import User

    asha_headers = auth_headers("asha@claimdesk.test")

    summary_before = client.get("/api/claims/summary", headers=asha_headers).json()

    # Admin creates a new employee without manager_id -> defaults to Asha Kapoor
    create_user_resp = client.post(
        "/api/users",
        headers=asha_headers,
        json={
            "name": "Ravi Verma",
            "email": "ravi@claimdesk.test",
            "password": "Password123!",
            "role": "EMPLOYEE",
            "manager_id": None,
        },
    )
    assert create_user_resp.status_code == 201
    asha_me = client.get("/api/auth/me", headers=asha_headers).json()
    assert create_user_resp.json()["manager_id"] == asha_me["id"]

    ravi_headers = auth_headers("ravi@claimdesk.test")

    # Ravi submits two claims, including CLIENT_ENTERTAINMENT
    claim_ent_resp = client.post(
        "/api/claims",
        headers=ravi_headers,
        json={
            "category": "CLIENT_ENTERTAINMENT",
            "amount": 2500.00,
            "expense_date": "2026-11-25",
            "merchant": "The Table",
            "description": "Client lunch",
            "receipt_attached": True,
        },
    )
    assert claim_ent_resp.status_code == 201
    c1_id = claim_ent_resp.json()["id"]
    assert claim_ent_resp.json()["category"] == "CLIENT_ENTERTAINMENT"

    claim_meal_resp = client.post(
        "/api/claims",
        headers=ravi_headers,
        json={
            "category": "MEALS",
            "amount": 400.00,
            "expense_date": "2026-11-26",
            "merchant": "Cafe",
            "description": "Team coffee",
            "receipt_attached": False,
        },
    )
    assert claim_meal_resp.status_code == 201
    c2_id = claim_meal_resp.json()["id"]

    # Asha's dashboard list and summary must include both claims
    asha_list = client.get("/api/claims", headers=asha_headers)
    assert asha_list.status_code == 200
    asha_claim_ids = [c["id"] for c in asha_list.json()]
    assert c1_id in asha_claim_ids
    assert c2_id in asha_claim_ids

    summary_after = client.get("/api/claims/summary", headers=asha_headers).json()
    assert summary_after["all"]["count"] == summary_before["all"]["count"] + 2
    assert summary_after["SUBMITTED"]["count"] == summary_before["SUBMITTED"]["count"] + 2

    # Asha can view detail and sees approve/reject/ai_review in allowed_actions
    detail_resp = client.get(f"/api/claims/{c1_id}", headers=asha_headers)
    assert detail_resp.status_code == 200
    assert "approve" in detail_resp.json()["allowed_actions"]
    assert "reject" in detail_resp.json()["allowed_actions"]
    assert "ai_review" in detail_resp.json()["allowed_actions"]

    # Asha can approve c1 and reject c2
    approve_resp = client.post(f"/api/claims/{c1_id}/approve", headers=asha_headers)
    assert approve_resp.status_code == 200
    assert approve_resp.json()["status"] == "APPROVED"

    reject_resp = client.post(
        f"/api/claims/{c2_id}/reject",
        headers=asha_headers,
        json={"reason": "Missing details"},
    )
    assert reject_resp.status_code == 200
    assert reject_resp.json()["status"] == "REJECTED"

    # Cleanup
    db.query(Claim).filter(Claim.id.in_([c1_id, c2_id])).delete(synchronize_session=False)
    db.query(User).filter(User.email == "ravi@claimdesk.test").delete(synchronize_session=False)
    db.commit()
