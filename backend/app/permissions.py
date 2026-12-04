from typing import List
from sqlalchemy import or_
from sqlalchemy.orm import Query

from app.models import Claim, User


def can_view(user: User, claim: Claim) -> bool:
    """Pure predicate: can `user` view `claim`?

    True if any of:
    - user is the owner
    - user is a MANAGER and the owner reports to user (owner.manager_id == user.id)
    - user is FINANCE and claim status is APPROVED or PAID
    - user is ADMIN and the owner has no manager (owner.manager_id is None) or reports to user (owner.manager_id == user.id)
    """
    if claim.owner_id == user.id:
        return True

    owner_manager_id = claim.owner.manager_id if claim.owner else None

    if user.role == "MANAGER":
        return owner_manager_id == user.id

    if user.role == "FINANCE":
        return claim.status in ["APPROVED", "PAID"]

    if user.role == "ADMIN":
        return owner_manager_id is None or owner_manager_id == user.id

    return False


def can_decide(user: User, claim: Claim) -> bool:
    """Pure predicate: can `user` decide (approve/reject) `claim`?

    - Cannot approve or reject own claim.
    - MANAGER can decide claims of direct reports (owner.manager_id == user.id).
    - ADMIN can decide claims of users with no manager (owner.manager_id is None) or direct reports (owner.manager_id == user.id).
    - Other roles cannot decide.
    """
    if claim.owner_id == user.id:
        return False

    owner_manager_id = claim.owner.manager_id if claim.owner else None

    if user.role == "MANAGER":
        return owner_manager_id == user.id

    if user.role == "ADMIN":
        return owner_manager_id is None or owner_manager_id == user.id

    return False


def can_pay(user: User, claim: Claim) -> bool:
    """Pure predicate: can `user` mark `claim` as paid?

    - FINANCE role only.
    - Cannot pay own claim.
    """
    if claim.owner_id == user.id:
        return False

    return user.role == "FINANCE"


def can_ai_review(user: User, claim: Claim) -> bool:
    """Pure predicate: can `user` request or view AI review on `claim`?

    Same permission rule as `can_decide`, ignoring claim status.
    """
    return can_decide(user, claim)


def visible_claims_query(user: User, query: Query) -> Query:
    """Apply SQL filter equivalent to `can_view` for the current user."""
    if user.role == "EMPLOYEE":
        return query.filter(Claim.owner_id == user.id)

    if user.role == "MANAGER":
        return query.join(Claim.owner).filter(
            or_(Claim.owner_id == user.id, User.manager_id == user.id)
        )

    if user.role == "FINANCE":
        return query.filter(
            or_(Claim.owner_id == user.id, Claim.status.in_(["APPROVED", "PAID"]))
        )

    if user.role == "ADMIN":
        return query.join(Claim.owner).filter(
            or_(
                Claim.owner_id == user.id,
                User.manager_id.is_(None),
                User.manager_id == user.id,
            )
        )

    return query.filter(Claim.owner_id == user.id)


def compute_allowed_actions(user: User, claim: Claim) -> List[str]:
    """Compute permitted user actions based on RBAC and current claim status.

    Returns a subset of: ["approve", "reject", "pay", "ai_review"].
    """
    actions = []
    if can_decide(user, claim) and claim.status == "SUBMITTED":
        actions.append("approve")
        actions.append("reject")

    if can_pay(user, claim) and claim.status == "APPROVED":
        actions.append("pay")

    if can_ai_review(user, claim):
        actions.append("ai_review")

    return actions
