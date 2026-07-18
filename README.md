<<<<<<< HEAD
# User Payout Management System

## Overview
This project implements a FastAPI backend for affiliate-sale payout management with SQLite and SQLAlchemy. It models users, sales, payouts, and brands while keeping the ledger as the single source of truth for balance calculations.

## Architecture
- app/models.py contains the SQLAlchemy entities.
- app/services/ contains the business logic for users, sales, and payouts.
- app/routers/ exposes REST endpoints for the system.
- app/database.py manages the SQLite connection and schema creation.

## ER Diagram
```mermaid
erDiagram
  USER ||--o{ SALE : has
  USER ||--o{ PAYOUT : has
  SALE ||--o{ PAYOUT : generates
  BRAND ||--o{ SALE : referenced
```

## API Overview
- POST /sales
- POST /sales/{sale_id}/advance-payout
- POST /payouts/advance/run
- POST /sales/{sale_id}/reconcile
- POST /payouts/{payout_id}/mark-failed
- POST /users/{user_id}/withdraw
- GET /users/{user_id}/balance
- GET /users/{user_id}/transactions

## Design Decisions
### Ledger-first balance model
The balance is derived from payouts rather than stored as a separate mutable counter. This makes the system auditable and allows failed payouts to be reversed by updating the ledger status and recalculating the balance.

### Idempotency via unique constraint
Advance payouts are idempotent because a sale can only have one advance payout row. This is enforced by the database constraint in the payouts table, so concurrent calls cannot create duplicate advance rows.

### SQLite trade-offs
SQLite is ideal for local development and zero-setup demos. It is simple and portable, but it should be replaced with Postgres or MySQL for production workloads that need higher write concurrency and stronger operational tooling.

### Scaling path
To scale, the service can move to a transactional database with connection pooling, add background workers for payout processing, and use optimistic locking or row-level locks for more complex reconciliation workflows.

## Edge Cases Covered
- Double advance payout runs are no-ops.
- Reconciliation is only allowed once per sale.
- Withdrawals are restricted to one every 24 hours.
- Over-withdrawal is rejected.
- Failed payouts are credited back to the user's balance.
- Reconciliation without an advance uses the full earning.
- Concurrent advance triggers are prevented by the unique constraint.

## Running the Project
```bash
python -m uvicorn app.main:app --reload
```

## Running Tests
```bash
python -m pytest -q
```

## Seed Example
```bash
python seed_example.py
```
=======
# faym_assignment
>>>>>>> 53bc5dd1194abb8e9a491a24c3854002c7a6c9b1
