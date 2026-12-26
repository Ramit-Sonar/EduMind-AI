from pydantic import BaseModel, Field, ConfigDict


class DocumentResponse(BaseModel):
    id: str
    originalFilename: str
    contentType: str
    sizeBytes: int
    status: str
    createdAt: str


class DocumentUploadResponse(BaseModel):
    message: str
    document: DocumentResponse


class DocumentListResponse(BaseModel):
    documents: list[DocumentResponse]


class DocumentDetailResponse(BaseModel):
    document: DocumentResponse


class DocumentDeleteResponse(BaseModel):
    message: str

class RetrievalRequest(BaseModel):

    model_config = ConfigDict(populate_by_name=True)

    question: str = Field(
        min_length=2,
        max_length=2000
    )

    top_k: int = Field(
        default=5,
        alias="topK",
        ge=1,
        le=20
    )