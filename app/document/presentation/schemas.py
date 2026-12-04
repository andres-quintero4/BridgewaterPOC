from datetime import datetime

from pydantic import BaseModel

from app.document.domain.document import Document


class PageOut(BaseModel):
    page_number: int
    content: str
    format: str


class UploadedDocumentOut(BaseModel):
    document_id: str
    filename: str
    parser: str
    status: str


class UploadResponse(BaseModel):
    documents: list[UploadedDocumentOut]


class DocumentOut(UploadedDocumentOut):
    created_at: datetime
    completed_at: datetime | None
    pages: list[PageOut] | None
    summary: str | None
    error: str | None


def to_uploaded(document: Document) -> UploadedDocumentOut:
    return UploadedDocumentOut(
        document_id=document.document_id,
        filename=document.filename,
        parser=document.parser,
        status=document.status.value,
    )


def to_document_out(document: Document) -> DocumentOut:
    return DocumentOut(
        **to_uploaded(document).model_dump(),
        created_at=document.created_at,
        completed_at=document.completed_at,
        pages=(
            [PageOut(**vars(p)) for p in document.pages] if document.pages is not None else None
        ),
        summary=document.summary,
        error=document.error,
    )
