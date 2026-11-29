from datetime import datetime
from sqlalchemy import (
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON
from sqlalchemy.orm import relationship

from app.db import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    role = Column(String(50), nullable=False)  # EMPLOYEE, MANAGER, FINANCE, ADMIN
    manager_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)

    # Relationships
    manager = relationship("User", remote_side=[id], backref="direct_reports")
    claims = relationship("Claim", back_populates="owner", foreign_keys="Claim.owner_id")
    ai_reviews_requested = relationship("AIReview", back_populates="requested_by")


class Claim(Base):
    __tablename__ = "claims"

    id = Column(Integer, primary_key=True, index=True)
    owner_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(50), nullable=False)  # MEALS, CLIENT_ENTERTAINMENT, TRAVEL, OTHER
    amount = Column(Numeric(12, 2), nullable=False)
    expense_date = Column(Date, nullable=False)
    merchant = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    receipt_attached = Column(Boolean, nullable=False, default=False)
    status = Column(String(50), nullable=False, default="SUBMITTED", index=True)  # SUBMITTED, APPROVED, PAID, REJECTED
    rejection_reason = Column(Text, nullable=True)
    decided_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    decided_at = Column(DateTime, nullable=True)
    paid_by_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    paid_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, nullable=False, default=func.now())

    # Relationships
    owner = relationship("User", foreign_keys=[owner_id], back_populates="claims")
    decided_by = relationship("User", foreign_keys=[decided_by_id])
    paid_by = relationship("User", foreign_keys=[paid_by_id])
    ai_reviews = relationship("AIReview", back_populates="claim", cascade="all, delete-orphan")

    @property
    def display_ref(self) -> str:
        return f"C-{self.id:02d}"
    

class AIReview(Base):
    __tablename__ = "ai_reviews"

    id = Column(Integer, primary_key=True, index=True)
    claim_id = Column(Integer, ForeignKey("claims.id", ondelete="CASCADE"), nullable=False, index=True)
    requested_by_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    result_json = Column(JSON, nullable=False)
    created_at = Column(DateTime, nullable=False, default=func.now())

    # Relationships
    claim = relationship("Claim", back_populates="ai_reviews")
    requested_by = relationship("User", back_populates="ai_reviews_requested")
