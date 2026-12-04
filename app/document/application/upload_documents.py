from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from app.document.application.ports import DocumentRepository, JobQueue, PdfStore
from app.document.domain.document import Document
from app.document.domain.errors import UnsupportedParserError
from app.document.domain.pdf import validate_pdf


@dataclass(frozen=True)
class UploadedFile:
    filename: str
    content: bytes


class UploadDocuments:
    def __init__(
        self,
        repository: DocumentRepository,
        pdf_store: PdfStore,
        queue: JobQueue,
        parsers: set[str],
        max_bytes: int,
        now: Callable[[], datetime],
        new_id: Callable[[], str],
    ) -> None:
        self._repository = repository
        self._pdf_store = pdf_store
        self._queue = queue
        self._parsers = parsers
        self._max_bytes = max_bytes
        self._now = now
        self._new_id = new_id

    async def execute(self, files: list[UploadedFile], parser: str) -> list[Document]:
        if parser not in self._parsers:
            raise UnsupportedParserError(f"Unsupported parser '{parser}'")
        # Validate everything first so a bad file never leaves a partial upload behind.
        for file in files:
            validate_pdf(file.content, self._max_bytes)

        documents: list[Document] = []
        for file in files:
            document = Document.create(self._new_id(), file.filename, parser, self._now())
            await self._pdf_store.save(document.document_id, file.content)
            await self._repository.save(document)
            await self._queue.enqueue(document.document_id)
            documents.append(document)
        return documents
