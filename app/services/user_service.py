from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Payout, User
from app.schemas import BalanceBreakdown, BalanceResponse, PayoutResponse, TransactionListResponse, UserCreate, UserResponse, WithdrawalRequest, WithdrawalResponse


class UserService:
    def __init__(self, db: Session):
        self.db = db

    def create_user(self, payload: UserCreate) -> UserResponse:
        user = User(name=payload.name)
        self.db.add(user)
        self.db.commit()
        self.db.refresh(user)
        return UserResponse.model_validate(user)

    def get_user(self, user_id: int) -> UserResponse:
        user = self.db.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return UserResponse.model_validate(user)

    def get_balance(self, user_id: int) -> BalanceResponse:
        user = self.db.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        self._sync_user_balance(user)
        breakdown = self._build_breakdown(user)
        return BalanceResponse(
            user_id=user.id,
            name=user.name,
            withdrawable_balance=user.withdrawable_balance,
            breakdown=breakdown,
        )

    def get_transactions(self, user_id: int) -> TransactionListResponse:
        user = self.db.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        txs = self.db.query(Payout).filter(Payout.user_id == user_id).order_by(Payout.created_at.asc()).all()
        return TransactionListResponse(user_id=user.id, transactions=[PayoutResponse.model_validate(tx) for tx in txs])

    def withdraw(self, user_id: int, payload: WithdrawalRequest) -> WithdrawalResponse:
        user = self.db.get(User, user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")

        self._sync_user_balance(user)
        if user.last_withdrawal_at and datetime.utcnow() - user.last_withdrawal_at < timedelta(hours=24):
            delta = timedelta(hours=24) - (datetime.utcnow() - user.last_withdrawal_at)
            seconds = int(delta.total_seconds())
            hours, remainder = divmod(seconds, 3600)
            minutes, secs = divmod(remainder, 60)
            detail = f"Only one withdrawal every 24 hours. Try again in {hours}h {minutes}m {secs}s."
            raise HTTPException(status_code=400, detail=detail)

        if payload.amount > user.withdrawable_balance:
            raise HTTPException(status_code=400, detail="Withdrawal amount exceeds current balance")

        payout = Payout(user_id=user.id, sale_id=None, type="withdrawal", amount=payload.amount, status="success")
        self.db.add(payout)
        user.last_withdrawal_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(payout)
        self._sync_user_balance(user)
        self.db.commit()
        self.db.refresh(user)
        return WithdrawalResponse(payout_id=payout.id, amount=payload.amount, remaining_balance=user.withdrawable_balance)

    def _sync_user_balance(self, user: User) -> None:
        balance = self._calculate_balance(user.id)
        user.withdrawable_balance = round(balance, 2)

    def _calculate_balance(self, user_id: int) -> float:
        txs = self.db.query(Payout).filter(Payout.user_id == user_id, Payout.status == "success").all()
        credits = sum(tx.amount for tx in txs if tx.type in {"advance", "final"})
        withdrawals = sum(tx.amount for tx in txs if tx.type == "withdrawal")
        return round(credits - withdrawals, 2)

    def _build_breakdown(self, user: User) -> BalanceBreakdown:
        txs = self.db.query(Payout).filter(Payout.user_id == user.id, Payout.status == "success").all()
        advance_total = sum(tx.amount for tx in txs if tx.type == "advance")
        final_total = sum(tx.amount for tx in txs if tx.type == "final")
        withdrawals_total = sum(tx.amount for tx in txs if tx.type == "withdrawal")

        return BalanceBreakdown(advance=round(advance_total, 2), final=round(final_total, 2), withdrawals=round(withdrawals_total, 2))
