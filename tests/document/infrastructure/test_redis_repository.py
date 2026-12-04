from datetime import UTC, datetime

import fakeredis
import pytest

from app.document.domain.document import Document
from app.document.domain.page import Page
from app.document.domain.status import DocumentStatus
from app.document.infrastructure.redis_pdf_store import RedisPdfStore
from app.document.infrastructure.redis_repository import RedisDocumentRepository

T0 = datetime(2026, 1, 1, tzinfo=UTC)


@pytest.fixture
def redis():
    return fakeredis.FakeAsyncRedis()


async def test_roundtrip_of_a_completed_document_with_pages(redis) -> None:
    repo = RedisDocumentRepository(redis, ttl_seconds=60)
    doc = Document.create("d1", "a.pdf", "gemini", T0)
    doc.start_processing()
    doc.complete([Page(1, "# Title", "markdown")], "sum", T0)
    await repo.save(doc)
    assert await repo.get("d1") == doc


async def test_roundtrip_of_a_queued_document_keeps_optional_fields_empty(redis) -> None:
    repo = RedisDocumentRepository(redis, ttl_seconds=60)
    doc = Document.create("d1", "a.pdf", "pypdf", T0)
    await repo.save(doc)
    loaded = await repo.get("d1")
    assert loaded is not None
    assert loaded.status is DocumentStatus.QUEUED
    assert loaded.pages is None and loaded.summary is None and loaded.completed_at is None


async def test_unknown_document_returns_none(redis) -> None:
    assert await RedisDocumentRepository(redis, ttl_seconds=60).get("nope") is None


async def test_documents_and_pdfs_expire(redis) -> None:
    await RedisDocumentRepository(redis, ttl_seconds=60).save(
        Document.create("d1", "a", "pypdf", T0)
    )
    await RedisPdfStore(redis, ttl_seconds=60).save("d1", b"%PDF-bytes")
    assert 0 < await redis.ttl("doc:d1") <= 60
    assert 0 < await redis.ttl("doc:d1:pdf") <= 60


async def test_pdf_store_roundtrip_and_missing(redis) -> None:
    store = RedisPdfStore(redis, ttl_seconds=60)
    await store.save("d1", b"\x00%PDF binary\xff")
    assert await store.load("d1") == b"\x00%PDF binary\xff"
    assert await store.load("missing") is None
