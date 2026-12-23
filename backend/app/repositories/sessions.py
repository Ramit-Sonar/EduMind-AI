
from datetime import datetime, timedelta, timezone

from pymongo import ReturnDocument


async def create_session(db, user_id, token_digest, ttl_days):
    """
    Save a new login session.
    """

    now = datetime.now(timezone.utc)

    session = {
        "userId": user_id,
        "tokenDigest": token_digest,
        "createdAt": now,
        "expiresAt": now + timedelta(days=ttl_days)
    }

    await db.sessions.insert_one(session)

    return session


async def get_session(db, token_digest):
    """
    Find an active, unexpired session.
    """

    now = datetime.now(timezone.utc)

    return await db.sessions.find_one({
        "tokenDigest": token_digest,
        "expiresAt": {"$gt": now}
    })


async def delete_session(db, token_digest):
    """
    Delete a session during logout.
    """

    await db.sessions.delete_one({
        "tokenDigest": token_digest
    })
