from decimal import Decimal
from typing import List, Optional
from fastapi import APIRouter, Depends, Query, Request, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.db import get_db
from app.errors import AppException
from app.models import Claim, User
from app.permissions import can_decide, can_pay, can_view, visible_claims_query
from app.schemas import (
    ClaimCreate,
    ClaimResponse,
    ClaimStatus,
    ClaimsSummaryResponse,
    RejectRequest,
)
from app.services.claims import (
    build_claim_response,
    execute_approve,
    execute_pay,
    execute_reject,
)

router = APIRouter(prefix="/claims", tags=["Claims"])


@router.post("", response_model=ClaimResponse, status_code=status.HTTP_201_CREATED)
def create_claim(
    claim_in: ClaimCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Submit a new expense claim.

    All non-admin users can submit claims for themselves.
    Status defaults to SUBMITTED.
    Admins cannot submit claims.
    """
    if current_user.role == "ADMIN":
        raise AppException(403, "FORBIDDEN", "Admins cannot submit claims")

    claim = Claim(
        owner_id=current_user.id,
        category=claim_in.category.value,
        amount=claim_in.amount,
        expense_date=claim_in.expense_date,
        merchant=claim_in.merchant,
        description=claim_in.description,
        receipt_attached=claim_in.receipt_attached,
        status="SUBMITTED",
    )
    db.add(claim)
    db.commit()
    db.refresh(claim)
    return build_claim_response(claim, current_user)


@router.get("", response_model=List[ClaimResponse])
def list_claims(
    status: Optional[ClaimStatus] = Query(None, description="Optional status filter"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List claims visible to the current user under RBAC rules."""
    query = db.query(Claim)
    query = visible_claims_query(current_user, query)

    if status:
        query = query.filter(Claim.status == status.value)

    claims = query.order_by(Claim.id.asc()).all()
    return [build_claim_response(c, current_user) for c in claims]


@router.get("/summary", response_model=ClaimsSummaryResponse)
def get_claims_summary(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Counts claims and sums amounts by status using the same visibility rules as GET /api/claims."""
    query = db.query(
        Claim.status,
        func.count(Claim.id),
        func.coalesce(func.sum(Claim.amount), 0),
    )
    query = visible_claims_query(current_user, query)
    rows = query.group_by(Claim.status).all()

    result = {
        "all": {"count": 0, "total_amount": "0.00"},
        "SUBMITTED": {"count": 0, "total_amount": "0.00"},
        "APPROVED": {"count": 0, "total_amount": "0.00"},
        "REJECTED": {"count": 0, "total_amount": "0.00"},
        "PAID": {"count": 0, "total_amount": "0.00"},
    }

    total_count = 0
    total_sum = Decimal("0.00")

    for status_val, count_val, sum_val in rows:
        if status_val in result:
            amount_dec = Decimal(str(sum_val or 0)).quantize(Decimal("0.01"))
            result[status_val] = {
                "count": int(count_val),
                "total_amount": f"{amount_dec:.2f}",
            }
            total_count += int(count_val)
            total_sum += amount_dec

    result["all"] = {
        "count": total_count,
        "total_amount": f"{total_sum:.2f}",
    }

    return result


@router.get("/{id}", response_model=ClaimResponse)
def get_claim_by_id(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Retrieve details of a single claim.

    Order of checks:
    1. 401 (Auth via get_current_user)
    2. 404 (Claim does not exist)
    3. 403 (Claim exists but user not authorized to view)
    """
    claim = db.query(Claim).filter(Claim.id == id).first()
    if not claim:
        raise AppException(
            status_code=404,
            code="NOT_FOUND",
            message=f"Claim with id {id} not found",
        )

    if not can_view(current_user, claim):
        raise AppException(
            status_code=403,
            code="FORBIDDEN",
            message="You do not have permission to view this claim",
        )

    return build_claim_response(claim, current_user)


@router.post("/{id}/approve", response_model=ClaimResponse)
def approve_claim(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Approve a claim.

    Order of checks: 401 -> 404 -> 403 -> 409
    """
    claim = db.query(Claim).filter(Claim.id == id).first()
    if not claim:
        raise AppException(
            status_code=404,
            code="NOT_FOUND",
            message=f"Claim with id {id} not found",
        )

    if not can_decide(current_user, claim):
        raise AppException(
            status_code=403,
            code="FORBIDDEN",
            message="You do not have permission to approve this claim",
        )

    execute_approve(claim, current_user, db)
    return build_claim_response(claim, current_user)


@router.post("/{id}/reject", response_model=ClaimResponse)
async def reject_claim(
    id: int,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Reject a claim with a reason.

    Order of checks: 401 -> 404 -> 403 -> 422 -> 409
    Rejection reason validation is performed manually after authorization.
    """
    claim = db.query(Claim).filter(Claim.id == id).first()
    if not claim:
        raise AppException(
            status_code=404,
            code="NOT_FOUND",
            message=f"Claim with id {id} not found",
        )

    if not can_decide(current_user, claim):
        raise AppException(
            status_code=403,
            code="FORBIDDEN",
            message="You do not have permission to reject this claim",
        )

    # 422 Body validation handled manually after authorization
    try:
        body = await request.json()
    except Exception:
        body = {}

    reason = body.get("reason") if isinstance(body, dict) else None
    if not reason or not str(reason).strip():
        raise AppException(
            status_code=422,
            code="VALIDATION_ERROR",
            message="Rejection reason is required and cannot be empty",
            details=[{"loc": "body -> reason", "msg": "Rejection reason cannot be empty"}],
        )

    execute_reject(claim, current_user, str(reason).strip(), db)
    return build_claim_response(claim, current_user)


@router.post("/{id}/pay", response_model=ClaimResponse)
def pay_claim(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Mark an approved claim as paid.

    Order of checks: 401 -> 404 -> 403 -> 409
    """
    claim = db.query(Claim).filter(Claim.id == id).first()
    if not claim:
        raise AppException(
            status_code=404,
            code="NOT_FOUND",
            message=f"Claim with id {id} not found",
        )

    if not can_pay(current_user, claim):
        raise AppException(
            status_code=403,
            code="FORBIDDEN",
            message="You do not have permission to pay this claim",
        )

    execute_pay(claim, current_user, db)
    return build_claim_response(claim, current_user)
