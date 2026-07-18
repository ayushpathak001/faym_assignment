from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import AdvancePayoutResponse, PayoutResponse
from app.services.payout_service import PayoutService
from app.services.sale_service import SaleService

router = APIRouter(prefix="/payouts", tags=["payouts"])


@router.post("/advance/run", response_model=list[AdvancePayoutResponse])
def run_batch_advance_payout(db: Session = Depends(get_db)):
    return SaleService(db).run_batch_advance_payout()


@router.post("/{payout_id}/mark-failed", response_model=PayoutResponse)
def mark_failed(payout_id: int, db: Session = Depends(get_db)):
    return PayoutService(db).mark_failed(payout_id)
