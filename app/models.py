from datetime import datetime

from sqlalchemy import CheckConstraint, Column, DateTime, Float, ForeignKey, Integer, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    withdrawable_balance = Column(Float, default=0.0, nullable=False)
    last_withdrawal_at = Column(DateTime, nullable=True)

    sales = relationship("Sale", back_populates="user", cascade="all, delete-orphan")
    payouts = relationship("Payout", back_populates="user", cascade="all, delete-orphan")


class Brand(Base):
    __tablename__ = "brands"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False, unique=True)


class Sale(Base):
    __tablename__ = "sales"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    brand = Column(String(100), nullable=False)
    status = Column(String(20), nullable=False, default="pending")
    earning = Column(Float, nullable=False)
    advance_paid_amount = Column(Float, nullable=False, default=0.0)
    advance_paid_at = Column(DateTime, nullable=True)
    reconciled_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("status IN ('pending','approved','rejected')", name="ck_sales_status"),
    )

    user = relationship("User", back_populates="sales")
    payouts = relationship("Payout", back_populates="sale", cascade="all, delete-orphan")


class Payout(Base):
    __tablename__ = "payouts"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    sale_id = Column(Integer, ForeignKey("sales.id"), nullable=True, index=True)
    type = Column(String(20), nullable=False)
    amount = Column(Float, nullable=False)
    status = Column(String(20), nullable=False, default="initiated")
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        CheckConstraint("type IN ('advance','final','withdrawal')", name="ck_payout_type"),
        CheckConstraint("status IN ('initiated','success','failed','cancelled','rejected')", name="ck_payout_status"),
    )

    user = relationship("User", back_populates="payouts")
    sale = relationship("Sale", back_populates="payouts")
