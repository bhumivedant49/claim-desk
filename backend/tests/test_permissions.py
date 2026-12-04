from app.models import Claim, User
from app.permissions import can_decide, can_pay, can_view


def test_employee_permissions(db):
    priya = db.query(User).filter(User.email == "priya@claimdesk.test").first()
    arjun = db.query(User).filter(User.email == "arjun@claimdesk.test").first()
    
    priya_claim = db.query(Claim).filter(Claim.owner_id == priya.id).first()
    arjun_claim = db.query(Claim).filter(Claim.owner_id == arjun.id).first()

    # Employee can view own, but not another employee's
    assert can_view(priya, priya_claim) is True
    assert can_view(priya, arjun_claim) is False

    # Employee cannot decide or pay
    assert can_decide(priya, priya_claim) is False
    assert can_decide(priya, arjun_claim) is False
    assert can_pay(priya, priya_claim) is False


def test_manager_permissions(db):
    neha = db.query(User).filter(User.email == "neha@claimdesk.test").first()
    priya = db.query(User).filter(User.email == "priya@claimdesk.test").first()
    kabir = db.query(User).filter(User.email == "kabir@claimdesk.test").first()

    priya_claim = db.query(Claim).filter(Claim.owner_id == priya.id).first()  # Direct report
    kabir_claim = db.query(Claim).filter(Claim.owner_id == kabir.id).first()  # Rohan's report
    neha_claim = db.query(Claim).filter(Claim.owner_id == neha.id).first()    # Own claim

    # Manager can view own and direct reports', but not other manager's reports
    assert can_view(neha, priya_claim) is True
    assert can_view(neha, neha_claim) is True
    assert can_view(neha, kabir_claim) is False

    # Manager can decide direct report's claim, but cannot decide own claim or other report's claim
    assert can_decide(neha, priya_claim) is True
    assert can_decide(neha, neha_claim) is False
    assert can_decide(neha, kabir_claim) is False


def test_admin_permissions(db):
    asha = db.query(User).filter(User.email == "asha@claimdesk.test").first()
    neha = db.query(User).filter(User.email == "neha@claimdesk.test").first()
    priya = db.query(User).filter(User.email == "priya@claimdesk.test").first()

    neha_claim = db.query(Claim).filter(Claim.owner_id == neha.id).first()    # Managerless owner
    priya_claim = db.query(Claim).filter(Claim.owner_id == priya.id).first()  # Has manager Neha

    # Admin can view managerless users' claims, but not users who report to a manager
    assert can_view(asha, neha_claim) is True
    assert can_view(asha, priya_claim) is False

    # Admin can decide managerless users' claims
    assert can_decide(asha, neha_claim) is True
    assert can_decide(asha, priya_claim) is False

    # Admin cannot pay claims
    assert can_pay(asha, neha_claim) is False


def test_admin_permissions_direct_reports(db):
    from app.auth import hash_password
    import datetime

    asha = db.query(User).filter(User.email == "asha@claimdesk.test").first()

    direct_report = User(
        name="Direct Report",
        email="direct_report_perm@claimdesk.test",
        password_hash=hash_password("Demo@12345"),
        role="EMPLOYEE",
        manager_id=asha.id,
    )
    db.add(direct_report)
    db.commit()
    db.refresh(direct_report)

    claim = Claim(
        owner_id=direct_report.id,
        category="CLIENT_ENTERTAINMENT",
        amount=1500.0,
        expense_date=datetime.date(2026, 11, 20),
        merchant="Taj",
        description="Client dinner",
        status="SUBMITTED",
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)

    assert can_view(asha, claim) is True
    assert can_decide(asha, claim) is True
    assert can_pay(asha, claim) is False

    db.delete(claim)
    db.delete(direct_report)
    db.commit()


def test_finance_permissions(db):
    meera = db.query(User).filter(User.email == "meera@claimdesk.test").first()
    priya = db.query(User).filter(User.email == "priya@claimdesk.test").first()

    submitted_claim = db.query(Claim).filter(Claim.owner_id == priya.id, Claim.status == "SUBMITTED").first()
    
    # Finance cannot view SUBMITTED claims of others
    assert can_view(meera, submitted_claim) is False

    # Once approved, Finance can view
    submitted_claim.status = "APPROVED"
    assert can_view(meera, submitted_claim) is True

    # Finance can pay approved claims of others
    assert can_pay(meera, submitted_claim) is True

    # Finance cannot decide (approve/reject)
    assert can_decide(meera, submitted_claim) is False

    # Reset
    submitted_claim.status = "SUBMITTED"
