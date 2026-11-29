from datetime import datetime, timezone
from sqlalchemy.orm import Session

from app.models import Claim, User
from app.permissions import compute_allowed_actions
from app.schemas import ClaimResponse
from app.state_machine import validate_transition


def build_claim_response(claim: Claim, user: User) -> ClaimResponse:
    """Format a Claim ORM object into a response schema with allowed_actions."""
    allowed_actions = compute_allowed_actions(user, claim)
    return ClaimResponse(
        id=claim.id,
        display_ref=claim.display_ref,
        owner_id=claim.owner_id,
        owner_name=claim.owner.name if claim.owner else "Unknown",
        category=claim.category,
        amount=float(claim.amount),
        expense_date=claim.expense_date,
        merchant=claim.merchant,
        description=claim.description,
        receipt_attached=claim.receipt_attached,
        status=claim.status,
        rejection_reason=claim.rejection_reason,
        decided_by_id=claim.decided_by_id,
        decided_by_name=claim.decided_by.name if claim.decided_by else None,
        decided_at=claim.decided_at,
        paid_by_id=claim.paid_by_id,
        paid_by_name=claim.paid_by.name if claim.paid_by else None,
        paid_at=claim.paid_at,
        created_at=claim.created_at,
        allowed_actions=allowed_actions,
    )


def execute_approve(claim: Claim, user: User, db: Session) -> Claim:
    """Transition claim status to APPROVED and record decision metadata."""
    validate_transition(claim.status, "APPROVED")
    claim.status = "APPROVED"
    claim.decided_by_id = user.id
    claim.decided_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(claim)
    return claim


def execute_reject(claim: Claim, user: User, reason: str, db: Session) -> Claim:
    """Transition claim status to REJECTED and record rejection metadata."""
    validate_transition(claim.status, "REJECTED")
    claim.status = "REJECTED"
    claim.decided_by_id = user.id
    claim.decided_at = datetime.now(timezone.utc)
    claim.rejection_reason = reason
    db.commit()
    db.refresh(claim)
    return claim


def execute_pay(claim: Claim, user: User, db: Session) -> Claim:
    """Transition claim status to PAID and record payment metadata."""
    validate_transition(claim.status, "PAID")
    claim.status = "PAID"
    claim.paid_by_id = user.id
    claim.paid_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(claim)
    return claim
