import pytest

from app.document.application.upload_documents import UploadDocuments, UploadedFile
from app.document.domain.errors import FileTooLargeError, InvalidPdfError, UnsupportedParserError
from app.document.domain.status import DocumentStatus
from tests.document.application.fakes import PDF, FakeQueue, InMemoryPdfStore, InMemoryRepo, clock


def make(max_bytes: int = 1000):
    repo, store, queue = InMemoryRepo(), InMemoryPdfStore(), FakeQueue()
    ids = iter(["id1", "id2", "id3"])
    uc = UploadDocuments(
        repo,
        store,
        queue,
        parsers={"pypdf", "gemini"},
        max_bytes=max_bytes,
        now=clock,
        new_id=lambda: next(ids),
    )
    return uc, repo, store, queue


async def test_valid_files_are_stored_saved_as_queued_and_enqueued() -> None:
    uc, repo, store, queue = make()
    docs = await uc.execute([UploadedFile("a.pdf", PDF), UploadedFile("b.pdf", PDF)], "pypdf")
    assert [d.document_id for d in docs] == ["id1", "id2"]
    assert all(d.status is DocumentStatus.QUEUED and d.parser == "pypdf" for d in docs)
    assert store.files == {"id1": PDF, "id2": PDF}
    assert queue.enqueued == ["id1", "id2"]
    assert repo.docs["id1"].filename == "a.pdf"


async def test_non_pdf_content_is_rejected_and_nothing_is_persisted_for_any_file() -> None:
    uc, repo, store, queue = make()
    with pytest.raises(InvalidPdfError):
        await uc.execute(
            [UploadedFile("a.pdf", PDF), UploadedFile("evil.pdf", b"MZ not a pdf")], "pypdf"
        )
    assert not repo.docs and not store.files and not queue.enqueued


async def test_oversized_file_is_rejected() -> None:
    uc, repo, _, queue = make(max_bytes=5)
    with pytest.raises(FileTooLargeError):
        await uc.execute([UploadedFile("a.pdf", PDF)], "pypdf")
    assert not repo.docs and not queue.enqueued


async def test_unknown_parser_is_rejected() -> None:
    uc, repo, _, _ = make()
    with pytest.raises(UnsupportedParserError):
        await uc.execute([UploadedFile("a.pdf", PDF)], "nope")
    assert not repo.docs
