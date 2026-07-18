from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.models import Payout, User
from app.schemas import PayoutResponse


class PayoutService:
    def __init__(self, db: Session):
        self.db = db

    def mark_failed(self, payout_id: int) -> PayoutResponse:
        payout = self.db.get(Payout, payout_id)
        if not payout:
            raise HTTPException(status_code=404, detail="Payout not found")
        if payout.status != "success":
            raise HTTPException(status_code=400, detail="Only successful payouts can be marked failed")

        payout.status = "failed"
        self.db.commit()
        self.db.refresh(payout)
        self._sync_user_balance(payout.user_id)
        return PayoutResponse.model_validate(payout)

    def _sync_user_balance(self, user_id: int) -> None:
        user = self.db.get(User, user_id)
        if user is None:
            return
        txs = self.db.query(Payout).filter(Payout.user_id == user_id, Payout.status == "success").all()
        credits = sum(tx.amount for tx in txs if tx.type in {"advance", "final"})
        withdrawals = sum(tx.amount for tx in txs if tx.type == "withdrawal")
        user.withdrawable_balance = round(credits - withdrawals, 2)
