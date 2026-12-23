from datetime import datetime, timedelta, timezone

from app.models.session import SessionModel


async def create_session(
    db,
    user_id,
    token_digest: str,
    ttl_days: int
):

    now = datetime.now(timezone.utc)

    session = SessionModel(
        userId=user_id,
        tokenDigest=token_digest,
        createdAt=now,
        expiresAt=now + timedelta(days=ttl_days)
    )

    session_document = session.model_dump(by_alias=True)

    await db.sessions.insert_one(session_document)

    return session_document


async def get_session(db, token_digest: str):

    now = datetime.now(timezone.utc)

    return await db.sessions.find_one({
        "tokenDigest": token_digest,
        "expiresAt": {"$gt": now}
    })


async def delete_session(db, token_digest: str):

    await db.sessions.delete_one({
        "tokenDigest": token_digest
    })