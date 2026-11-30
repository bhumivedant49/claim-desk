from datetime import date, datetime
from decimal import Decimal
from enum import Enum
from typing import Any, Dict, List, Optional
from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserRole(str, Enum):
    EMPLOYEE = "EMPLOYEE"
    MANAGER = "MANAGER"
    FINANCE = "FINANCE"
    ADMIN = "ADMIN"


class ClaimCategory(str, Enum):
    MEALS = "MEALS"
    CLIENT_ENTERTAINMENT = "CLIENT_ENTERTAINMENT"
    TRAVEL = "TRAVEL"
    OTHER = "OTHER"


class ClaimStatus(str, Enum):
    SUBMITTED = "SUBMITTED"
    APPROVED = "APPROVED"
    PAID = "PAID"
    REJECTED = "REJECTED"


# --- Auth Schemas ---

class LoginRequest(BaseModel):
    email: str
    password: str


class UserResponse(BaseModel):
    id: int
    name: str
    email: str
    role: UserRole
    manager_id: Optional[int] = None

    model_config = ConfigDict(from_attributes=True)


class UserCreate(BaseModel):
    name: str = Field(..., min_length=1)
    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=8)
    role: str
    manager_id: Optional[int] = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, v: str) -> str:
        if not v.strip():
            raise ValueError("Name cannot be empty")
        return v.strip()

    @field_validator("role")
    @classmethod
    def validate_role(cls, v: str) -> str:
        valid_roles = ["EMPLOYEE", "MANAGER", "FINANCE"]
        if v == "ADMIN":
            raise ValueError("Cannot create users with role ADMIN")
        if v not in valid_roles:
            raise ValueError(f"Invalid role string '{v}'. Must be one of: {', '.join(valid_roles)}")
        return v


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserResponse


# --- Claim Schemas ---

class ClaimCreate(BaseModel):
    category: ClaimCategory
    amount: Decimal
    expense_date: date
    merchant: str
    description: str
    receipt_attached: bool = False

    @field_validator("amount")
    @classmethod
    def validate_amount(cls, v: Decimal) -> Decimal:
        if v <= 0:
            raise ValueError("Amount must be greater than zero")
        return round(v, 2)

    @field_validator("merchant")
    @classmethod
    def validate_merchant(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Merchant name cannot be empty")
        return s

    @field_validator("description")
    @classmethod
    def validate_description(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Description cannot be empty")
        return s

    @field_validator("expense_date")
    @classmethod
    def validate_expense_date(cls, v: date) -> date:
        if v > date.today():
            raise ValueError("Expense date cannot be in the future")
        return v


class RejectRequest(BaseModel):
    reason: Optional[str] = None


class ClaimResponse(BaseModel):
    id: int
    display_ref: str
    owner_id: int
    owner_name: str
    category: ClaimCategory
    amount: float
    expense_date: date
    merchant: str
    description: str
    receipt_attached: bool
    status: ClaimStatus
    rejection_reason: Optional[str] = None
    decided_by_id: Optional[int] = None
    decided_by_name: Optional[str] = None
    decided_at: Optional[datetime] = None
    paid_by_id: Optional[int] = None
    paid_by_name: Optional[str] = None
    paid_at: Optional[datetime] = None
    created_at: datetime
    allowed_actions: List[str] = []

    model_config = ConfigDict(from_attributes=True)


class StatusSummary(BaseModel):
    count: int = 0
    total_amount: str = "0.00"


class ClaimsSummaryResponse(BaseModel):
    all: StatusSummary
    SUBMITTED: StatusSummary
    APPROVED: StatusSummary
    REJECTED: StatusSummary
    PAID: StatusSummary


# --- AI Review Schemas ---

class AIReviewViolation(BaseModel):
    rule: str
    explanation: str


class AIToolCall(BaseModel):
    step: int
    tool: str
    args: Dict[str, Any]
    ok: bool
    result: Any


class AIReviewResult(BaseModel):
    review_type: str  # POLICY_REVIEW or OUTCOME_SUMMARY
    recommendation: Optional[str] = None  # APPROVE, REJECT, NEEDS_INFO, or null
    violations: List[AIReviewViolation] = []
    summary: str
    security_flags: List[str] = []
    tool_calls: List[AIToolCall] = []
    model: str
    created_at: str


class AIReviewResponse(BaseModel):
    id: int
    claim_id: int
    requested_by_id: int
    result: AIReviewResult
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)
