import asyncio

from app.document.application.ports import Job
from app.document.application.process_document import ProcessDocument
from app.document.application.process_job import UNEXPECTED_ERROR, ProcessJob
from app.document.domain.document import Document
from app.document.domain.errors import ParsingError
from app.document.domain.status import DocumentStatus
from tests.document.application.fakes import (
    PDF,
    FakeQueue,
    InMemoryPdfStore,
    InMemoryRepo,
    StubParser,
    StubSummarizer,
    clock,
)


async def setup(parser: StubParser, max_attempts: int = 3, job_timeout: float = 5):
    repo, store, queue = InMemoryRepo(), InMemoryPdfStore(), FakeQueue()
    await repo.save(Document.create("d1", "a.pdf", "pypdf", clock()))
    await store.save("d1", PDF)
    process = ProcessDocument(repo, store, {"pypdf": parser}, StubSummarizer(), now=clock)
    return (
        ProcessJob(
            process,
            repo,
            queue,
            max_attempts=max_attempts,
            job_timeout_seconds=job_timeout,
            now=clock,
        ),
        repo,
        queue,
    )


async def test_successful_job_is_acked() -> None:
    handler, repo, queue = await setup(StubParser())
    job = Job("m1", "d1", 1)
    await handler.handle(job)
    assert queue.acked == [job]
    assert repo.docs["d1"].status is DocumentStatus.COMPLETED


async def test_failure_before_max_attempts_is_not_acked_so_it_can_be_reclaimed() -> None:
    handler, repo, queue = await setup(StubParser(error=ParsingError("bad")))
    await handler.handle(Job("m1", "d1", 1))
    assert queue.acked == []
    assert repo.docs["d1"].status is DocumentStatus.PROCESSING


async def test_failure_at_max_attempts_marks_failed_with_safe_message_and_acks() -> None:
    handler, repo, queue = await setup(StubParser(error=ParsingError("bad pdf")), max_attempts=3)
    job = Job("m1", "d1", 3)
    await handler.handle(job)
    assert repo.docs["d1"].status is DocumentStatus.FAILED
    assert repo.docs["d1"].error == "bad pdf"
    assert queue.acked == [job]


async def test_unexpected_exception_details_are_not_stored() -> None:
    handler, repo, queue = await setup(
        StubParser(error=RuntimeError("secret key=abc")), max_attempts=1
    )
    await handler.handle(Job("m1", "d1", 1))
    assert repo.docs["d1"].error == UNEXPECTED_ERROR


async def test_job_for_missing_document_is_acked_and_dropped() -> None:
    handler, _, queue = await setup(StubParser())
    job = Job("m9", "gone", 1)
    await handler.handle(job)
    assert queue.acked == [job]


async def test_job_redelivered_beyond_max_attempts_is_failed_without_processing() -> None:
    # A poison message that keeps killing workers must not loop forever (M2).
    parser = StubParser()
    handler, repo, queue = await setup(parser, max_attempts=3)
    job = Job("m1", "d1", 4)
    await handler.handle(job)
    assert parser.calls == 0
    assert repo.docs["d1"].status is DocumentStatus.FAILED
    assert repo.docs["d1"].error == "Processing failed repeatedly"
    assert queue.acked == [job]


class SlowParser(StubParser):
    async def parse(self, pdf: bytes):
        await asyncio.sleep(1)
        return await super().parse(pdf)


async def test_job_exceeding_the_time_limit_is_a_failure_with_a_clear_message() -> None:
    # The limit keeps a job shorter than claim_idle_ms so a healthy worker is not robbed (M1).
    handler, repo, queue = await setup(SlowParser(), max_attempts=1, job_timeout=0.01)
    await handler.handle(Job("m1", "d1", 1))
    assert repo.docs["d1"].status is DocumentStatus.FAILED
    assert repo.docs["d1"].error == "Processing timed out"


async def test_permanent_error_fails_immediately_without_waiting_for_retries() -> None:
    from app.document.domain.errors import UnreadablePdfError

    handler, repo, queue = await setup(
        StubParser(error=UnreadablePdfError("Could not read the PDF")), max_attempts=3
    )
    job = Job("m1", "d1", 1)
    await handler.handle(job)
    assert repo.docs["d1"].status is DocumentStatus.FAILED
    assert repo.docs["d1"].error == "Could not read the PDF"
    assert queue.acked == [job]
