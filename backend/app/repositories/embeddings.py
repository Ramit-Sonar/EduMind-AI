from datetime import datetime, timezone
from pymongo import UpdateOne


async def save_chunk_embeddings(
    db,
    chunk_embeddings: list[dict]
):
    if not chunk_embeddings:
        return 0

    now = datetime.now(timezone.utc)

    operations = []

    for item in chunk_embeddings:

        operations.append(
            UpdateOne(
                {"_id": item["_id"]},
                {
                    "$set": {
                        "embedding": item["embedding"],
                        "embeddingModel": item["embeddingModel"],
                        "embeddedAt": now
                    }
                }
            )
        )

    result = await db.document_chunks.bulk_write(
        operations,
        ordered=False
    )

    return result.modified_count