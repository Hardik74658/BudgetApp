"""Seed helper to populate the database with initial demo data."""
from __future__ import annotations

import uuid

from ..core.security import hash_password, now_utc
from .client import get_database


async def seed_initial_data() -> None:
    """Populate the database with deterministic demo records for first run."""

    db = get_database()
    meta = await db.meta.find_one({"key": "seeded"})
    if meta:
        return

    now = now_utc().isoformat()

    demo_id = str(uuid.uuid4())
    alice_id = str(uuid.uuid4())
    bob_id = str(uuid.uuid4())

    await db.users.insert_many(
        [
            {
                "id": demo_id,
                "email": "demo@pulsebudget.dev",
                "hashed_password": hash_password("demo12345"),
                "name": "Demo User",
                "created_at": now,
                "updated_at": now,
                "token_version": 1,
                "providers": ["password"],
            },
            {
                "id": alice_id,
                "email": "alice@example.com",
                "hashed_password": hash_password("password"),
                "name": "Alice",
                "created_at": now,
                "updated_at": now,
                "token_version": 1,
                "providers": ["password"],
            },
            {
                "id": bob_id,
                "email": "bob@example.com",
                "hashed_password": hash_password("password"),
                "name": "Bob",
                "created_at": now,
                "updated_at": now,
                "token_version": 1,
                "providers": ["password"],
            },
        ]
    )

    categories = {
        name: str(uuid.uuid4())
        for name in ["Food", "Transport", "Bills", "Entertainment", "Rent"]
    }

    await db.categories.insert_many(
        [
            {
                "id": cat_id,
                "user_id": demo_id,
                "name": name,
                "icon": "",
                "color": "",
                "created_at": now,
                "updated_at": now,
            }
            for name, cat_id in categories.items()
        ]
    )

    cash_id = str(uuid.uuid4())
    bank_id = str(uuid.uuid4())
    wallet_id = str(uuid.uuid4())

    await db.accounts.insert_many(
        [
            {
                "id": cash_id,
                "user_id": demo_id,
                "name": "Cash",
                "type": "cash",
                "currency": "INR",
                "balance": 2000.0,
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": bank_id,
                "user_id": demo_id,
                "name": "Bank",
                "type": "bank",
                "currency": "INR",
                "balance": 15000.0,
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": wallet_id,
                "user_id": demo_id,
                "name": "Wallet",
                "type": "wallet",
                "currency": "INR",
                "balance": 1200.0,
                "created_at": now,
                "updated_at": now,
            },
        ]
    )

    t1_id = str(uuid.uuid4())
    t2_id = str(uuid.uuid4())
    t3_id = str(uuid.uuid4())

    await db.transactions.insert_many(
        [
            {
                "id": t1_id,
                "user_id": demo_id,
                "title": "Groceries",
                "amount": 452.5,
                "currency": "INR",
                "type": "expense",
                "from_account_id": cash_id,
                "to_account_id": None,
                "category_id": categories["Food"],
                "date": now,
                "note": "Market",
                "owes": [{"user_id": alice_id, "amount": 226.25, "status": "open"}],
                "settled": False,
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": t2_id,
                "user_id": demo_id,
                "title": "Salary",
                "amount": 25000.0,
                "currency": "INR",
                "type": "income",
                "from_account_id": bank_id,
                "to_account_id": None,
                "category_id": None,
                "date": now,
                "note": None,
                "owes": None,
                "settled": True,
                "created_at": now,
                "updated_at": now,
            },
            {
                "id": t3_id,
                "user_id": alice_id,
                "title": "Dinner",
                "amount": 1200.0,
                "currency": "INR",
                "type": "expense",
                "from_account_id": None,
                "to_account_id": None,
                "category_id": None,
                "date": now,
                "note": None,
                "owes": [{"user_id": demo_id, "amount": 400.0, "status": "open"}],
                "settled": False,
                "created_at": now,
                "updated_at": now,
            },
        ]
    )

    await db.accounts.update_one({"id": cash_id}, {"$inc": {"balance": -452.5}})
    await db.accounts.update_one({"id": bank_id}, {"$inc": {"balance": 25000.0}})

    await db.meta.insert_one({"key": "seeded", "at": now, "value": True})
