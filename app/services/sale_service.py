from datetime import datetime

from fastapi import HTTPException
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import Payout, Sale, User
from app.schemas import AdvancePayoutResponse, ReconcileResponse, SaleCreate, SaleResponse


class SaleService:
    def __init__(self, db: Session):
        self.db = db

    def create_sale(self, payload: SaleCreate) -> SaleResponse:
        user = self.db.get(User, payload.user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        sale = Sale(user_id=payload.user_id, brand=payload.brand, earning=payload.earning)
        self.db.add(sale)
        self.db.commit()
        self.db.refresh(sale)
        return SaleResponse.model_validate(sale)

    def trigger_advance_payout(self, sale_id: int) -> AdvancePayoutResponse:
        sale = self.db.get(Sale, sale_id)
        if not sale:
            raise HTTPException(status_code=404, detail="Sale not found")
        if sale.status != "pending":
            raise HTTPException(status_code=400, detail="Only pending sales can receive advance payout")
        if sale.advance_paid_amount > 0:
            return AdvancePayoutResponse(id=sale.id, amount=sale.advance_paid_amount, idempotent=True)

        amount = round(sale.earning * 0.1, 2)
        payout = Payout(user_id=sale.user_id, sale_id=sale.id, type="advance", amount=amount, status="success")
        self.db.add(payout)
        sale.advance_paid_amount = amount
        sale.advance_paid_at = datetime.utcnow()
        try:
            self.db.commit()
        except IntegrityError:
            self.db.rollback()
            self.db.refresh(sale)
            if sale.advance_paid_amount > 0:
                return AdvancePayoutResponse(id=sale.id, amount=sale.advance_paid_amount, idempotent=True)
            raise
        self.db.refresh(sale)
        self._sync_user_balance(sale.user_id)
        return AdvancePayoutResponse(id=sale.id, amount=amount, idempotent=False)

    def run_batch_advance_payout(self) -> list[AdvancePayoutResponse]:
        sales = self.db.query(Sale).filter(Sale.status == "pending", Sale.advance_paid_amount == 0).all()
        responses = []
        for sale in sales:
            responses.append(self.trigger_advance_payout(sale.id))
        return responses

    def reconcile_sale(self, sale_id: int, status: str) -> ReconcileResponse:
        sale = self.db.get(Sale, sale_id)
        if not sale:
            raise HTTPException(status_code=404, detail="Sale not found")
        if sale.reconciled_at is not None:
            raise HTTPException(status_code=400, detail="Sale already reconciled")

        existing_final = self.db.query(Payout).filter(Payout.sale_id == sale.id, Payout.type == "final").first()
        if existing_final is None:
            if status == "approved":
                final_amount = round(sale.earning - sale.advance_paid_amount, 2)
                payout = Payout(user_id=sale.user_id, sale_id=sale.id, type="final", amount=final_amount, status="success")
            else:
                payout = Payout(user_id=sale.user_id, sale_id=sale.id, type="final", amount=-round(sale.advance_paid_amount, 2), status="success")
                final_amount = -round(sale.advance_paid_amount, 2)
            self.db.add(payout)
        else:
            final_amount = existing_final.amount
        sale.status = status
        sale.reconciled_at = datetime.utcnow()
        self.db.commit()
        self.db.refresh(sale)
        self._sync_user_balance(sale.user_id)
        return ReconcileResponse(sale_id=sale.id, status=status, final_amount=final_amount)

    def _sync_user_balance(self, user_id: int) -> None:
        user = self.db.get(User, user_id)
        if user is None:
            return
        txs = self.db.query(Payout).filter(Payout.user_id == user_id, Payout.status == "success").all()
        credits = sum(tx.amount for tx in txs if tx.type in {"advance", "final"})
        withdrawals = sum(tx.amount for tx in txs if tx.type == "withdrawal")
        user.withdrawable_balance = round(credits - withdrawals, 2)
