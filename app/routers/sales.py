from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import AdvancePayoutResponse, ReconcileRequest, ReconcileResponse, SaleCreate, SaleResponse
from app.services.sale_service import SaleService

router = APIRouter(prefix="/sales", tags=["sales"])


@router.post("", response_model=SaleResponse)
def create_sale(payload: SaleCreate, db: Session = Depends(get_db)):
    return SaleService(db).create_sale(payload)


@router.post("/{sale_id}/advance-payout", response_model=AdvancePayoutResponse)
def advance_payout(sale_id: int, db: Session = Depends(get_db)):
    return SaleService(db).trigger_advance_payout(sale_id)


@router.post("/{sale_id}/reconcile", response_model=ReconcileResponse)
def reconcile_sale(sale_id: int, payload: ReconcileRequest, db: Session = Depends(get_db)):
    return SaleService(db).reconcile_sale(sale_id, payload.status)
