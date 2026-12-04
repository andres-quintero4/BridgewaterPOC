from dataclasses import dataclass
from typing import Protocol

from app.document.domain.document import Document
from app.document.domain.parsed import ParsedDocument


@dataclass(frozen=True)
class Job:
    message_id: str
    document_id: str
    delivery_count: int


class DocumentRepository(Protocol):
    async def save(self, document: Document) -> None: ...

    async def get(self, document_id: str) -> Document | None: ...


class PdfStore(Protocol):
    async def save(self, document_id: str, content: bytes) -> None: ...

    async def load(self, document_id: str) -> bytes | None: ...


class JobQueue(Protocol):
    async def enqueue(self, document_id: str) -> None: ...

    async def read(self, block_ms: int) -> Job | None: ...

    async def claim_stale(self, min_idle_ms: int) -> list[Job]: ...

    async def ack(self, job: Job) -> None: ...


class DocumentParser(Protocol):
    async def parse(self, pdf: bytes) -> ParsedDocument: ...


class Summarizer(Protocol):
    async def summarize(self, text: str) -> str: ...
