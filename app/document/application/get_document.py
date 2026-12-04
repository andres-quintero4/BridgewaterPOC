from app.document.application.ports import DocumentRepository
from app.document.domain.document import Document
from app.document.domain.errors import DocumentNotFoundError


class GetDocument:
    def __init__(self, repository: DocumentRepository) -> None:
        self._repository = repository

    async def execute(self, document_id: str) -> Document:
        document = await self._repository.get(document_id)
        if document is None:
            raise DocumentNotFoundError("Document not found")
        return document
