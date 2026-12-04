from datetime import UTC, datetime

import pytest

from app.document.domain.document import Document
from app.document.domain.errors import InvalidTransitionError
from app.document.domain.page import Page
from app.document.domain.status import DocumentStatus

T0 = datetime(2026, 1, 1, tzinfo=UTC)
T1 = datetime(2026, 1, 1, 0, 1, tzinfo=UTC)
PAGES = [Page(page_number=1, content="hello", format="text")]


def new_doc() -> Document:
    return Document.create(document_id="d1", filename="a.pdf", parser="pypdf", now=T0)


def test_new_document_is_queued_with_creation_time() -> None:
    doc = new_doc()
    assert doc.status is DocumentStatus.QUEUED
    assert doc.created_at == T0
    assert doc.completed_at is None
    assert doc.pages is None and doc.summary is None and doc.error is None


def test_start_processing_moves_queued_to_processing() -> None:
    doc = new_doc()
    doc.start_processing()
    assert doc.status is DocumentStatus.PROCESSING


def test_start_processing_is_allowed_again_for_retry_after_worker_crash() -> None:
    doc = new_doc()
    doc.start_processing()
    doc.start_processing()
    assert doc.status is DocumentStatus.PROCESSING


def test_complete_stores_pages_summary_and_completion_time() -> None:
    doc = new_doc()
    doc.start_processing()
    doc.complete(pages=PAGES, summary="sum", now=T1)
    assert doc.status is DocumentStatus.COMPLETED
    assert doc.pages == PAGES
    assert doc.summary == "sum"
    assert doc.completed_at == T1


def test_fail_stores_error_and_completion_time() -> None:
    doc = new_doc()
    doc.start_processing()
    doc.fail(error="boom", now=T1)
    assert doc.status is DocumentStatus.FAILED
    assert doc.error == "boom"
    assert doc.completed_at == T1


def test_queued_document_can_fail_when_retries_are_exhausted_before_processing() -> None:
    doc = new_doc()
    doc.fail(error="gave up", now=T1)
    assert doc.status is DocumentStatus.FAILED


def test_cannot_complete_a_document_that_was_never_started() -> None:
    with pytest.raises(InvalidTransitionError):
        new_doc().complete(pages=PAGES, summary="s", now=T1)


@pytest.mark.parametrize("terminal", ["complete", "fail"])
def test_terminal_states_reject_every_further_transition(terminal: str) -> None:
    doc = new_doc()
    doc.start_processing()
    if terminal == "complete":
        doc.complete(pages=PAGES, summary="s", now=T1)
    else:
        doc.fail(error="e", now=T1)
    assert doc.is_terminal
    with pytest.raises(InvalidTransitionError):
        doc.start_processing()
    with pytest.raises(InvalidTransitionError):
        doc.complete(pages=PAGES, summary="s", now=T1)
    with pytest.raises(InvalidTransitionError):
        doc.fail(error="e", now=T1)
