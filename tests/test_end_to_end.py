"""API -> Redis Stream -> worker -> Redis result -> API, with real adapters on fakeredis."""

import asyncio

import fakeredis
import httpx

from app.document.application.get_document import GetDocument
from app.document.application.process_document import ProcessDocument
from app.document.application.process_job import ProcessJob
from app.document.application.upload_documents import UploadDocuments
from app.document.application.worker_loop import WorkerLoop
from app.document.infrastructure.gemini_parser import GeminiPdfParser
from app.document.infrastructure.pypdf_parser import PyPdfParser
from app.document.infrastructure.redis_job_queue import RedisStreamsJobQueue
from app.document.infrastructure.redis_pdf_store import RedisPdfStore
from app.document.infrastructure.redis_repository import RedisDocumentRepository
from app.document.presentation.api import ApiDeps, create_app
from app.llm.application.summarize_text import SummarizeText
from tests.document.application.fakes import clock
from tests.pdf_fixtures import text_pdf


class FakeLlm:
    async def generate(self, prompt: str) -> str:
        return "A short summary."

    async def generate_from_pdf(self, prompt: str, pdf: bytes) -> str:
        return "<<<PAGE 1>>>\n# Parsed by AI"


class System:
    def __init__(self, max_attempts: int = 2) -> None:
        redis = fakeredis.FakeAsyncRedis()
        repo = RedisDocumentRepository(redis, ttl_seconds=60)
        store = RedisPdfStore(redis, ttl_seconds=60)
        self.queue = RedisStreamsJobQueue(redis, consumer="w1")
        ids = iter(f"doc{i}" for i in range(1, 100))
        upload = UploadDocuments(
            repo, store, self.queue, {"pypdf", "gemini"}, 10_000_000, clock, lambda: next(ids)
        )

        async def ready() -> bool:
            return True

        self.api = httpx.AsyncClient(
            transport=httpx.ASGITransport(
                app=create_app(ApiDeps(upload, GetDocument(repo), ready, 10_000_000, 10))
            ),
            base_url="http://t",
        )
        llm = FakeLlm()
        process = ProcessDocument(
            repo,
            store,
            {"pypdf": PyPdfParser(), "gemini": GeminiPdfParser(llm)},
            SummarizeText(llm, 10_000),
            clock,
        )
        handler = ProcessJob(process, repo, self.queue, max_attempts, 30, clock)
        self.worker = WorkerLoop(self.queue, handler, claim_idle_ms=0, block_ms=10)

    async def start(self) -> "System":
        await self.queue.ensure_group()
        return self

    async def drain(self) -> None:
        while await self.worker.run_once():
            pass


def pdf_part(pages: list[str], name: str = "a.pdf") -> tuple[str, tuple[str, bytes, str]]:
    return ("files", (name, text_pdf(pages), "application/pdf"))


async def test_pypdf_document_is_processed_and_retrievable() -> None:
    system = await System().start()
    r = await system.api.post("/api/v1/documents", files=[pdf_part(["Hello world", "Page two"])])
    assert r.status_code == 202
    doc_id = r.json()["documents"][0]["document_id"]
    assert (await system.api.get(f"/api/v1/documents/{doc_id}")).json()["status"] == "queued"

    await system.drain()

    body = (await system.api.get(f"/api/v1/documents/{doc_id}")).json()
    assert body["status"] == "completed"
    assert [p["page_number"] for p in body["pages"]] == [1, 2]
    assert "Hello world" in body["pages"][0]["content"]
    assert body["summary"] == "A short summary."
    assert body["completed_at"] is not None and body["error"] is None


async def test_gemini_parser_produces_markdown_pages() -> None:
    system = await System().start()
    r = await system.api.post(
        "/api/v1/documents", files=[pdf_part(["x"])], data={"parser": "gemini"}
    )
    doc_id = r.json()["documents"][0]["document_id"]
    await system.drain()
    body = (await system.api.get(f"/api/v1/documents/{doc_id}")).json()
    assert body["status"] == "completed"
    assert body["pages"] == [{"page_number": 1, "content": "# Parsed by AI", "format": "markdown"}]


async def test_many_concurrent_uploads_are_all_processed_exactly_once() -> None:
    system = await System().start()
    responses = await asyncio.gather(
        *(system.api.post("/api/v1/documents", files=[pdf_part([f"doc {i}"])]) for i in range(8))
    )
    ids = {r.json()["documents"][0]["document_id"] for r in responses}
    assert len(ids) == 8
    await system.drain()
    for doc_id in ids:
        body = (await system.api.get(f"/api/v1/documents/{doc_id}")).json()
        assert body["status"] == "completed"


async def test_unreadable_pdf_fails_immediately_with_a_safe_error() -> None:
    system = await System(max_attempts=2).start()
    broken = ("files", ("bad.pdf", b"%PDF-1.4 not really a pdf", "application/pdf"))
    r = await system.api.post("/api/v1/documents", files=[broken])
    doc_id = r.json()["documents"][0]["document_id"]

    await system.drain()

    body = (await system.api.get(f"/api/v1/documents/{doc_id}")).json()
    assert body["status"] == "failed"
    assert body["error"] == "Could not read the PDF"
    assert body["pages"] is None and body["summary"] is None
