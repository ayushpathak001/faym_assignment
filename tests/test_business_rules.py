import os
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.database import Base, get_db
from app.main import app
from app.models import Payout


@pytest.fixture()
def client():
    if os.path.exists("test_payouts.db"):
        os.remove("test_payouts.db")
    engine = create_engine("sqlite:///./test_payouts.db", connect_args={"check_same_thread": False})
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        test_client.app.state.db_session_factory = TestingSessionLocal
        yield test_client

    app.dependency_overrides.clear()
    Base.metadata.drop_all(bind=engine)
    engine.dispose()
    if os.path.exists("test_payouts.db"):
        os.remove("test_payouts.db")


def test_advance_payout_job_is_idempotent(client):
    user_response = client.post("/users", json={"name": "Ada"})
    user_id = user_response.json()["id"]

    sale_response = client.post("/sales", json={"user_id": user_id, "brand": "Acme", "earning": 100.0})
    sale_id = sale_response.json()["id"]

    first = client.post(f"/sales/{sale_id}/advance-payout")
    second = client.post(f"/sales/{sale_id}/advance-payout")

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["amount"] == 10.0
    assert second.json()["amount"] == 10.0
    assert second.json()["idempotent"] is True


def test_reconciling_twice_is_rejected(client):
    user_response = client.post("/users", json={"name": "Grace"})
    user_id = user_response.json()["id"]
    sale_response = client.post("/sales", json={"user_id": user_id, "brand": "Beta", "earning": 50.0})
    sale_id = sale_response.json()["id"]

    first = client.post(f"/sales/{sale_id}/reconcile", json={"status": "approved"})
    second = client.post(f"/sales/{sale_id}/reconcile", json={"status": "rejected"})

    assert first.status_code == 200
    assert second.status_code == 400
    assert "already reconciled" in second.json()["detail"].lower()


def test_withdrawal_twice_within_24_hours_is_rejected(client):
    user_response = client.post("/users", json={"name": "Linus"})
    user_id = user_response.json()["id"]
    client.post("/sales", json={"user_id": user_id, "brand": "Seed", "earning": 100.0})
    advance_response = client.post(f"/sales/1/advance-payout")
    assert advance_response.status_code == 200

    first = client.post(f"/users/{user_id}/withdraw", json={"amount": 10.0})
    assert first.status_code == 200

    second = client.post(f"/users/{user_id}/withdraw", json={"amount": 5.0})
    assert second.status_code == 400
    assert "24 hours" in second.json()["detail"] or "next allowed" in second.json()["detail"]


def test_withdrawal_more_than_balance_is_rejected(client):
    user_response = client.post("/users", json={"name": "Turing"})
    user_id = user_response.json()["id"]
    response = client.post(f"/users/{user_id}/withdraw", json={"amount": 5.0})
    assert response.status_code == 400
    assert "balance" in response.json()["detail"].lower()


def test_marking_payout_as_failed_requires_success_state(client):
    user_response = client.post("/users", json={"name": "Katherine"})
    user_id = user_response.json()["id"]
    sale_response = client.post("/sales", json={"user_id": user_id, "brand": "Gamma", "earning": 30.0})
    sale_id = sale_response.json()["id"]
    advance_response = client.post(f"/sales/{sale_id}/advance-payout")
    assert advance_response.status_code == 200

    failed_response = client.post("/payouts/999/mark-failed")
    assert failed_response.status_code == 404

    initiated_payout = Payout(user_id=user_id, sale_id=sale_id, type="final", amount=1.0, status="initiated")

    session = client.app.state.db_session_factory()
    session.add(initiated_payout)
    session.commit()
    session.refresh(initiated_payout)
    session.close()

    initiated_response = client.post(f"/payouts/{initiated_payout.id}/mark-failed")
    assert initiated_response.status_code == 400
    assert "successful" in initiated_response.json()["detail"].lower()


def test_reconcile_without_advance_payout_uses_full_earning(client):
    user_response = client.post("/users", json={"name": "Margaret"})
    user_id = user_response.json()["id"]
    sale_response = client.post("/sales", json={"user_id": user_id, "brand": "Delta", "earning": 60.0})
    sale_id = sale_response.json()["id"]

    reconcile_response = client.post(f"/sales/{sale_id}/reconcile", json={"status": "approved"})
    assert reconcile_response.status_code == 200
    assert reconcile_response.json()["status"] == "approved"
    assert reconcile_response.json()["final_amount"] == 60.0


def test_concurrent_advance_payout_triggers_only_create_one_payout(client):
    user_response = client.post("/users", json={"name": "Linus"})
    user_id = user_response.json()["id"]
    sale_response = client.post("/sales", json={"user_id": user_id, "brand": "Zeta", "earning": 80.0})
    sale_id = sale_response.json()["id"]

    def trigger_once():
        return client.post(f"/sales/{sale_id}/advance-payout")

    with ThreadPoolExecutor(max_workers=2) as executor:
        results = list(executor.map(lambda _: trigger_once(), range(2)))

    assert all(response.status_code == 200 for response in results)
    assert len({response.json()["amount"] for response in results}) == 1
