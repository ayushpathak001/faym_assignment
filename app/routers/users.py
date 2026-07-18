from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas import UserCreate, UserResponse, WithdrawalRequest, WithdrawalResponse, BalanceResponse, TransactionListResponse
from app.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["users"])


@router.post("", response_model=UserResponse)
def create_user(payload: UserCreate, db: Session = Depends(get_db)):
    return UserService(db).create_user(payload)


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: Session = Depends(get_db)):
    return UserService(db).get_user(user_id)


@router.get("/{user_id}/balance", response_model=BalanceResponse)
def get_balance(user_id: int, db: Session = Depends(get_db)):
    return UserService(db).get_balance(user_id)


@router.get("/{user_id}/transactions", response_model=TransactionListResponse)
def get_transactions(user_id: int, db: Session = Depends(get_db)):
    return UserService(db).get_transactions(user_id)


@router.post("/{user_id}/withdraw", response_model=WithdrawalResponse)
def withdraw(user_id: int, payload: WithdrawalRequest, db: Session = Depends(get_db)):
    return UserService(db).withdraw(user_id, payload)
