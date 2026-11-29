from datetime import datetime

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.ai.agent import run_review
from app.auth import get_current_user
from app.db import get_db
from app.errors import AppException
from app.models import AIReview, Claim, User
from app.permissions import can_ai_review
from app.schemas import AIReviewResult

router = APIRouter(prefix="/claims", tags=["AI Review"])


def _format_review(review: AIReview) -> dict:
    """Serialize an AIReview ORM object to the API response shape."""
    return {
        "id": review.id,
        "claim_id": review.claim_id,
        "requested_by_id": review.requested_by_id,
        "result": review.result_json,
        "created_at": review.created_at.isoformat() if review.created_at else None,
    }


@router.post("/{id}/ai-review", status_code=status.HTTP_200_OK)
def run_ai_review(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Run an AI policy review on a claim.

    Check order: 401 (auth) → 404 (claim) → 403 (permission).
    For non-SUBMITTED claims, returns an OUTCOME_SUMMARY without calling the LLM.
    All reviews are stored in ai_reviews.
    """
    # 404 — claim must exist
    claim = db.query(Claim).filter(Claim.id == id).first()
    if not claim:
        raise AppException(
            status_code=404,
            code="NOT_FOUND",
            message=f"Claim with id {id} not found",
        )

    # 403 — user must be allowed to review this claim
    if not can_ai_review(current_user, claim):
        raise AppException(
            status_code=403,
            code="FORBIDDEN",
            message="You do not have permission to run an AI review on this claim",
        )

    review = run_review(claim=claim, current_user=current_user, db=db)
    return _format_review(review)


@router.get("/{id}/ai-review", status_code=status.HTTP_200_OK)
def get_ai_review(
    id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Return the latest stored AI review for a claim.

    Returns 404 if no review has been run yet.
    Uses the same permission check as running a review.
    """
    claim = db.query(Claim).filter(Claim.id == id).first()
    if not claim:
        raise AppException(
            status_code=404,
            code="NOT_FOUND",
            message=f"Claim with id {id} not found",
        )

    if not can_ai_review(current_user, claim):
        raise AppException(
            status_code=403,
            code="FORBIDDEN",
            message="You do not have permission to view AI reviews for this claim",
        )

    review = (
        db.query(AIReview)
        .filter(AIReview.claim_id == id)
        .order_by(AIReview.created_at.desc())
        .first()
    )
    if not review:
        raise AppException(
            status_code=404,
            code="NOT_FOUND",
            message=f"No AI review found for claim {id}",
        )

    return _format_review(review)
