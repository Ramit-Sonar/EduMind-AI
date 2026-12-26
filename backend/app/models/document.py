from datetime import datetime
from typing import Literal

from bson import ObjectId
from pydantic import BaseModel, ConfigDict, Field


class DocumentModel(BaseModel):

    model_config = ConfigDict(
        populate_by_name=True,
        arbitrary_types_allowed=True
    )

    user_id: ObjectId = Field(alias="userId")

    original_filename: str = Field(alias="originalFilename")

    stored_filename: str = Field(alias="storedFilename")

    storage_path: str = Field(alias="storagePath")

    content_type: str = Field(alias="contentType")

    size_bytes: int = Field(
        alias="sizeBytes",
        gt=0
    )

    status: Literal["uploaded", "processing", "ready", "failed"] = "uploaded"

    created_at: datetime = Field(alias="createdAt")