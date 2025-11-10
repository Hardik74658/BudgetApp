"""MongoDB client helpers and lifecycle events."""
from __future__ import annotations

from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo import ASCENDING

from ..core.config import get_settings

_client = None
_database = None


def get_client():
    """Return a singleton instance of the Mongo client."""

    global _client
    if _client is None:
        settings = get_settings()
        _client = AsyncIOMotorClient(settings.mongo_url)
    return _client


def get_database():
    """Return the configured application database."""

    global _database
    if _database is None:
        settings = get_settings()
        _database = get_client()[settings.db_name]
    return _database


def get_collection(name: str):
    """Helper to fetch a specific collection."""

    return get_database()[name]


async def init_indexes() -> None:
    """Ensure essential database indexes exist."""

    db = get_database()
    await db.users.create_index([("email", ASCENDING)], unique=True)
    await db.users.create_index([("google_sub", ASCENDING)], unique=True, sparse=True)
    await db.accounts.create_index([("user_id", ASCENDING)])
    await db.categories.create_index([("user_id", ASCENDING), ("name", ASCENDING)])
    await db.transactions.create_index([("user_id", ASCENDING), ("date", ASCENDING)])
    await db.iou_requests.create_index([("requester_id", ASCENDING)])
    await db.iou_requests.create_index([("target_id", ASCENDING)])
    await db.edit_requests.create_index([("transaction_id", ASCENDING)])


async def connect_to_database() -> None:
    """Establish the database connection and run bootstrap tasks."""

    client = get_client()
    await client.server_info()  # Ensures connection or raises
    await init_indexes()


async def close_database_connection() -> None:
    """Close the MongoDB client on application shutdown."""

    global _client
    if _client is not None:
        _client.close()
        _client = None
