from pydantic import BaseModel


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