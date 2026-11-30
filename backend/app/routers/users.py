from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy import func
from sqlalchemy.orm import Session

from app.auth import get_current_user, hash_password
from app.db import get_db
from app.errors import AppException
from app.models import User
from app.schemas import UserCreate, UserResponse

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    user_in: UserCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Admin-only endpoint to provision a new user.

    - Only ADMIN can create users (403 for other roles).
    - Cannot create another ADMIN (422).
    - Minimum password length 8 characters (422).
    - Unique email required (422).
    - If manager_id is specified, it must point to an existing MANAGER or ADMIN (422).
    - If manager_id is omitted, defaults to the creating Admin.
    """
    if current_user.role != "ADMIN":
        raise AppException(status_code=403, code="FORBIDDEN", message="Only administrators can create users")

    # Check for duplicate email
    email_clean = user_in.email.strip().lower()
    existing = db.query(User).filter(func.lower(User.email) == email_clean).first()
    if existing:
        raise AppException(
            status_code=422,
            code="VALIDATION_ERROR",
            message="A user with this email already exists",
            details=[{"loc": ["body", "email"], "msg": "A user with this email already exists", "type": "value_error"}],
        )

    # Check manager_id validation
    if user_in.manager_id is not None:
        manager = db.query(User).filter(User.id == user_in.manager_id).first()
        if not manager or manager.role not in ["MANAGER", "ADMIN"]:
            raise AppException(
                status_code=422,
                code="VALIDATION_ERROR",
                message="Manager must be an existing user with role MANAGER or ADMIN",
                details=[{"loc": ["body", "manager_id"], "msg": "Manager must be a user with role MANAGER or ADMIN", "type": "value_error"}],
            )
        assigned_manager_id = user_in.manager_id
    else:
        # Defaults to the creating Admin as manager
        assigned_manager_id = current_user.id

    new_user = User(
        name=user_in.name,
        email=email_clean,
        role=user_in.role,
        password_hash=hash_password(user_in.password),
        manager_id=assigned_manager_id,
    )
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return new_user


@router.get("", response_model=List[UserResponse])
def list_users(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Admin-only endpoint to list all users in the system."""
    if current_user.role != "ADMIN":
        raise AppException(status_code=403, code="FORBIDDEN", message="Only administrators can view users")

    return db.query(User).order_by(User.id.asc()).all()
