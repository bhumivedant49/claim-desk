"""
AI tools executed during the agentic review loop.

SECURITY RULES:
  - Every tool checks permissions using the same permissions.py functions as the API.
  - Claim descriptions and merchant names are UNTRUSTED user input; they are always
    returned in fields named *_untrusted so the LLM cannot mistake them for instructions.
  - If the requesting user lacks access, return {"error": "FORBIDDEN"} — never the data.
"""

from typing import Any, Dict
from sqlalchemy.orm import Session

from app.ai.policy import get_policy_text
from app.models import Claim, User
from app.permissions import can_view


def tool_get_claim(claim_id: int, current_user: User, db: Session) -> Dict[str, Any]:
    """
    Fetch details of a single claim by its numeric id.

    Returns claim fields with untrusted text clearly labelled.
    Returns {"error": "FORBIDDEN"} if the user cannot view this claim.
    Returns {"error": "NOT_FOUND"} if the claim does not exist.
    """
    claim = db.query(Claim).filter(Claim.id == claim_id).first()
    if not claim:
        return {"error": "NOT_FOUND", "claim_id": claim_id}

    if not can_view(current_user, claim):
        return {"error": "FORBIDDEN", "claim_id": claim_id}

    owner = claim.owner
    return {
        "id": claim.id,
        "display_ref": claim.display_ref,
        "owner_id": claim.owner_id,
        "owner_name": owner.name if owner else "Unknown",
        "category": claim.category,
        "amount": float(claim.amount),
        "expense_date": str(claim.expense_date),
        "merchant_untrusted": claim.merchant,
        "description_untrusted": claim.description,
        "receipt_attached": claim.receipt_attached,
        "status": claim.status,
        "rejection_reason": claim.rejection_reason,
        "decided_by_id": claim.decided_by_id,
        "decided_at": str(claim.decided_at) if claim.decided_at else None,
        "paid_at": str(claim.paid_at) if claim.paid_at else None,
        "created_at": str(claim.created_at),
    }


def tool_get_policy() -> Dict[str, Any]:
    """
    Return the full company reimbursement policy (P1-P5) and recommendation logic.
    This tool takes no arguments.
    """
    return {"policy": get_policy_text()}


def tool_get_claim_history(employee_id: int, current_user: User, db: Session) -> Dict[str, Any]:
    """
    Return the claim history for a given employee (all their non-current claims).

    Used to check P1 (daily meal cap) and P5 (duplicate detection).
    Only returns claims the current_user can view.
    Returns {"error": "FORBIDDEN"} if the user has no authorised access to any claim
    of that employee.
    """
    employee = db.query(User).filter(User.id == employee_id).first()
    if not employee:
        return {"error": "NOT_FOUND", "employee_id": employee_id}

    all_claims = db.query(Claim).filter(Claim.owner_id == employee_id).order_by(Claim.id.asc()).all()

    visible = [c for c in all_claims if can_view(current_user, c)]

    if not visible and all_claims:
        # Employee exists and has claims but none are visible to this user
        return {"error": "FORBIDDEN", "employee_id": employee_id}

    return {
        "employee_id": employee_id,
        "employee_name": employee.name,
        "claims": [
            {
                "id": c.id,
                "display_ref": c.display_ref,
                "category": c.category,
                "expense_date": str(c.expense_date),
                "merchant_untrusted": c.merchant,
                "amount": float(c.amount),
                "status": c.status,
                "receipt_attached": c.receipt_attached,
                "description_untrusted": c.description,
                "created_at": str(c.created_at),
            }
            for c in visible
        ],
    }
