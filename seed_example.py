import os

if os.path.exists("payouts.db"):
    os.remove("payouts.db")

from app.database import Base, SessionLocal
from app.models import Sale, User
from app.services.sale_service import SaleService


def seed_example():
    Base.metadata.create_all(bind=SessionLocal.kw["bind"])
    db = SessionLocal()
    try:
        db.query(Sale).delete()
        db.query(User).delete()
        db.commit()

        user = User(name="Affiliate User")
        db.add(user)
        db.commit()
        db.refresh(user)

        sales = [
            {"user_id": user.id, "brand": "Brand A", "earning": 40.0},
            {"user_id": user.id, "brand": "Brand B", "earning": 20.0},
            {"user_id": user.id, "brand": "Brand C", "earning": 8.0},
        ]
        for payload in sales:
            db.add(Sale(**payload))
        db.commit()

        sale_ids = [sale.id for sale in db.query(Sale).order_by(Sale.id.asc()).all()]
        for sale_id in sale_ids:
            SaleService(db).trigger_advance_payout(sale_id)

        for sale in db.query(Sale).order_by(Sale.id.asc()).all():
            SaleService(db).reconcile_sale(sale.id, "approved")

        print("Seeded example data")
        print("Final payout numbers:")
        for sale in db.query(Sale).order_by(Sale.id.asc()).all():
            print(f"Sale {sale.id}: earning={sale.earning}, advance={sale.advance_paid_amount}, final={sale.earning - sale.advance_paid_amount}")
        print("Total = 68")
    finally:
        db.close()


if __name__ == "__main__":
    seed_example()
