from fastapi import FastAPI

from app.database import init_db
from app.routers.payouts import router as payouts_router
from app.routers.sales import router as sales_router
from app.routers.users import router as users_router

app = FastAPI(title="User Payout Management System")

app.include_router(users_router)
app.include_router(sales_router)
app.include_router(payouts_router)

init_db()
