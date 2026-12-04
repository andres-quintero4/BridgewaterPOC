from datetime import UTC, datetime

from app.document.application.ports import Job
from app.document.domain.document import Document
from app.document.domain.page import Page
from app.document.domain.parsed import ParsedDocument

NOW = datetime(2026, 1, 1, tzinfo=UTC)
PDF = b"%PDF-1.4 fake"


def clock() -> datetime:
    return NOW


class InMemoryRepo:
    def __init__(self) -> None:
        self.docs: dict[str, Document] = {}

    async def save(self, document: Document) -> None:
        self.docs[document.document_id] = document

    async def get(self, document_id: str) -> Document | None:
        return self.docs.get(document_id)


class InMemoryPdfStore:
    def __init__(self) -> None:
        self.files: dict[str, bytes] = {}

    async def save(self, document_id: str, content: bytes) -> None:
        self.files[document_id] = content

    async def load(self, document_id: str) -> bytes | None:
        return self.files.get(document_id)


class FakeQueue:
    def __init__(self) -> None:
        self.enqueued: list[str] = []
        self.acked: list[Job] = []

    async def enqueue(self, document_id: str) -> None:
        self.enqueued.append(document_id)

    async def read(self, block_ms: int) -> Job | None:
        return None

    async def claim_stale(self, min_idle_ms: int) -> list[Job]:
        return []

    async def ack(self, job: Job) -> None:
        self.acked.append(job)


class StubParser:
    def __init__(self, pages: list[Page] | None = None, error: Exception | None = None) -> None:
        self.pages = (
            pages if pages is not None else [Page(1, "hello", "text"), Page(2, "world", "text")]
        )
        self.error = error
        self.calls = 0

    async def parse(self, pdf: bytes) -> ParsedDocument:
        self.calls += 1
        if self.error:
            raise self.error
        return ParsedDocument(pages=self.pages)


class StubSummarizer:
    def __init__(self) -> None:
        self.texts: list[str] = []

    async def summarize(self, text: str) -> str:
        self.texts.append(text)
        return "SUMMARY"
