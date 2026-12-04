import httpx
import pytest

from app.document.application.get_document import GetDocument
from app.document.application.upload_documents import UploadDocuments
from app.document.presentation.api import ApiDeps, create_app
from tests.document.application.fakes import (
    PDF,
    FakeQueue,
    InMemoryPdfStore,
    InMemoryRepo,
    clock,
)

PDF_FILE = ("files", ("a.pdf", PDF, "application/pdf"))


class Env:
    def __init__(self, max_bytes: int = 1000, max_files: int = 3, ready: bool = True) -> None:
        self.repo, self.queue = InMemoryRepo(), FakeQueue()
        self.ids = iter(f"id{i}" for i in range(1, 50))

        async def check_ready() -> bool:
            return ready

        upload = UploadDocuments(
            self.repo,
            InMemoryPdfStore(),
            self.queue,
            parsers={"pypdf", "gemini"},
            max_bytes=max_bytes,
            now=clock,
            new_id=lambda: next(self.ids),
        )
        self.app = create_app(
            ApiDeps(upload, GetDocument(self.repo), check_ready, max_bytes, max_files)
        )


@pytest.fixture
async def env() -> Env:
    return Env()


async def client_for(env: Env) -> httpx.AsyncClient:
    return httpx.AsyncClient(transport=httpx.ASGITransport(app=env.app), base_url="http://t")


async def test_upload_returns_202_with_queued_document_and_enqueues_it(env: Env) -> None:
    async with await client_for(env) as c:
        r = await c.post("/api/v1/documents", files=[PDF_FILE], data={"parser": "gemini"})
    assert r.status_code == 202
    assert r.json() == {
        "documents": [
            {"document_id": "id1", "filename": "a.pdf", "parser": "gemini", "status": "queued"}
        ]
    }
    assert env.queue.enqueued == ["id1"]


async def test_parser_defaults_to_pypdf_and_multiple_files_get_distinct_ids(env: Env) -> None:
    async with await client_for(env) as c:
        r = await c.post("/api/v1/documents", files=[PDF_FILE, PDF_FILE])
    docs = r.json()["documents"]
    assert [d["document_id"] for d in docs] == ["id1", "id2"]
    assert {d["parser"] for d in docs} == {"pypdf"}


async def test_non_pdf_is_rejected_with_400(env: Env) -> None:
    async with await client_for(env) as c:
        r = await c.post("/api/v1/documents", files=[("files", ("x.pdf", b"hello", "text/plain"))])
    assert r.status_code == 400
    assert not env.queue.enqueued


async def test_oversized_file_is_rejected_with_413() -> None:
    env = Env(max_bytes=5)
    async with await client_for(env) as c:
        r = await c.post("/api/v1/documents", files=[PDF_FILE])
    assert r.status_code == 413


async def test_unknown_parser_is_rejected_with_400(env: Env) -> None:
    async with await client_for(env) as c:
        r = await c.post("/api/v1/documents", files=[PDF_FILE], data={"parser": "magic"})
    assert r.status_code == 400


async def test_missing_files_is_422(env: Env) -> None:
    async with await client_for(env) as c:
        r = await c.post("/api/v1/documents", data={"parser": "pypdf"})
    assert r.status_code == 422


async def test_too_many_files_is_400() -> None:
    env = Env(max_files=1)
    async with await client_for(env) as c:
        r = await c.post("/api/v1/documents", files=[PDF_FILE, PDF_FILE])
    assert r.status_code == 400
    assert not env.queue.enqueued


async def test_get_returns_status_without_results_while_queued(env: Env) -> None:
    async with await client_for(env) as c:
        await c.post("/api/v1/documents", files=[PDF_FILE])
        r = await c.get("/api/v1/documents/id1")
    body = r.json()
    assert r.status_code == 200
    assert body["status"] == "queued" and body["pages"] is None and body["summary"] is None
    assert body["completed_at"] is None and body["error"] is None


async def test_get_returns_pages_and_summary_when_completed(env: Env) -> None:
    from app.document.domain.page import Page

    async with await client_for(env) as c:
        await c.post("/api/v1/documents", files=[PDF_FILE])
        doc = env.repo.docs["id1"]
        doc.start_processing()
        doc.complete([Page(1, "hi", "text")], "sum", clock())
        r = await c.get("/api/v1/documents/id1")
    body = r.json()
    assert body["status"] == "completed" and body["summary"] == "sum"
    assert body["pages"] == [{"page_number": 1, "content": "hi", "format": "text"}]
    assert body["completed_at"] is not None


async def test_get_unknown_document_is_404(env: Env) -> None:
    async with await client_for(env) as c:
        assert (await c.get("/api/v1/documents/nope")).status_code == 404


async def test_health_is_always_ok_and_ready_reflects_dependencies() -> None:
    async with await client_for(Env(ready=True)) as c:
        assert (await c.get("/health")).json() == {"status": "ok"}
        assert (await c.get("/ready")).status_code == 200
    async with await client_for(Env(ready=False)) as c:
        assert (await c.get("/health")).status_code == 200
        assert (await c.get("/ready")).status_code == 503


async def test_declared_body_larger_than_the_request_limit_is_rejected_with_413() -> None:
    env = Env(max_bytes=100, max_files=2)
    async with await client_for(env) as c:
        big = ("files", ("a.pdf", PDF + b"x" * 5_000_000, "application/pdf"))
        r = await c.post("/api/v1/documents", files=[big])
    assert r.status_code == 413
    assert not env.queue.enqueued


async def test_streamed_body_without_content_length_is_cut_off_with_413() -> None:
    env = Env(max_bytes=100, max_files=2)

    async def body():
        yield b"--b\r\nContent-Disposition: form-data; name=files; filename=a.pdf\r\n\r\n"
        for _ in range(8):
            yield b"x" * 1_000_000

    async with await client_for(env) as c:
        r = await c.post(
            "/api/v1/documents",
            content=body(),
            headers={"content-type": "multipart/form-data; boundary=b"},
        )
    assert r.status_code == 413
