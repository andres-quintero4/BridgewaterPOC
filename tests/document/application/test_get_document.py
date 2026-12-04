import pytest

from app.document.application.get_document import GetDocument
from app.document.domain.document import Document
from app.document.domain.errors import DocumentNotFoundError
from tests.document.application.fakes import InMemoryRepo, clock


async def test_returns_existing_document() -> None:
    repo = InMemoryRepo()
    doc = Document.create("d1", "a.pdf", "pypdf", clock())
    await repo.save(doc)
    assert await GetDocument(repo).execute("d1") is doc


async def test_unknown_document_raises_not_found() -> None:
    with pytest.raises(DocumentNotFoundError):
        await GetDocument(InMemoryRepo()).execute("missing")
