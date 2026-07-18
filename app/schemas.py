from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict, Field


class UserCreate(BaseModel):
    name: str = Field(min_length=1)


class UserResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    withdrawable_balance: float
    last_withdrawal_at: Optional[datetime] = None


class BrandCreate(BaseModel):
    name: str = Field(min_length=1)


class SaleCreate(BaseModel):
    user_id: int
    brand: str
    earning: float = Field(gt=0)


class SaleResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    brand: str
    status: str
    earning: float
    advance_paid_amount: float
    advance_paid_at: Optional[datetime] = None
    reconciled_at: Optional[datetime] = None
    created_at: datetime


class PayoutResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    sale_id: Optional[int] = None
    type: str
    amount: float
    status: str
    created_at: datetime


class AdvancePayoutResponse(BaseModel):
    id: int
    amount: float
    idempotent: bool


class ReconcileRequest(BaseModel):
    status: str = Field(pattern="^(approved|rejected)$")


class ReconcileResponse(BaseModel):
    sale_id: int
    status: str
    final_amount: float


class BalanceBreakdown(BaseModel):
    advance: float
    final: float
    withdrawals: float


class BalanceResponse(BaseModel):
    user_id: int
    name: str
    withdrawable_balance: float
    breakdown: BalanceBreakdown


class TransactionListResponse(BaseModel):
    user_id: int
    transactions: List[PayoutResponse]


class WithdrawalRequest(BaseModel):
    amount: float = Field(gt=0)


class WithdrawalResponse(BaseModel):
    payout_id: int
    amount: float
    remaining_balance: float
