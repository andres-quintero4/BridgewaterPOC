import pytest

from app.document.application.process_document import NO_TEXT_SUMMARY, ProcessDocument
from app.document.domain.document import Document
from app.document.domain.errors import ParsingError
from app.document.domain.page import Page
from app.document.domain.status import DocumentStatus
from tests.document.application.fakes import (
    PDF,
    InMemoryPdfStore,
    InMemoryRepo,
    StubParser,
    StubSummarizer,
    clock,
)


async def setup(parser: StubParser | None = None):
    repo, store, summarizer = InMemoryRepo(), InMemoryPdfStore(), StubSummarizer()
    await repo.save(Document.create("d1", "a.pdf", "pypdf", clock()))
    await store.save("d1", PDF)
    parser = parser or StubParser()
    uc = ProcessDocument(repo, store, {"pypdf": parser}, summarizer, now=clock)
    return uc, repo, parser, summarizer


async def test_completes_with_pages_and_one_summary_of_the_whole_document() -> None:
    uc, repo, _, summarizer = await setup()
    await uc.execute("d1")
    doc = repo.docs["d1"]
    assert doc.status is DocumentStatus.COMPLETED
    assert [p.content for p in doc.pages or []] == ["hello", "world"]
    assert doc.summary == "SUMMARY"
    assert summarizer.texts == ["hello\n\nworld"]


async def test_already_terminal_document_is_skipped_for_idempotency() -> None:
    uc, repo, parser, _ = await setup()
    await uc.execute("d1")
    await uc.execute("d1")
    assert parser.calls == 1


async def test_parser_failure_propagates_and_leaves_document_processing_for_retry() -> None:
    uc, repo, _, _ = await setup(StubParser(error=ParsingError("bad pdf")))
    with pytest.raises(ParsingError):
        await uc.execute("d1")
    assert repo.docs["d1"].status is DocumentStatus.PROCESSING


async def test_document_without_text_gets_fixed_summary_without_calling_the_model() -> None:
    uc, repo, _, summarizer = await setup(StubParser(pages=[Page(1, "  ", "text")]))
    await uc.execute("d1")
    assert repo.docs["d1"].summary == NO_TEXT_SUMMARY
    assert summarizer.texts == []


async def test_summarizer_failure_is_wrapped_in_a_safe_domain_error() -> None:
    from app.document.domain.errors import SummarizationError

    uc, repo, _, summarizer = await setup()

    async def boom(text: str) -> str:
        raise RuntimeError("api key leaked in message")

    summarizer.summarize = boom  # type: ignore[method-assign]
    with pytest.raises(SummarizationError) as info:
        await uc.execute("d1")
    assert "api key" not in str(info.value)
