from dataclasses import dataclass
from datetime import datetime

from app.document.domain.errors import InvalidTransitionError
from app.document.domain.page import Page
from app.document.domain.status import DocumentStatus

_TERMINAL = {DocumentStatus.COMPLETED, DocumentStatus.FAILED}


@dataclass
class Document:
    document_id: str
    filename: str
    parser: str
    status: DocumentStatus
    created_at: datetime
    completed_at: datetime | None = None
    pages: list[Page] | None = None
    summary: str | None = None
    error: str | None = None

    @classmethod
    def create(cls, document_id: str, filename: str, parser: str, now: datetime) -> "Document":
        return cls(document_id, filename, parser, DocumentStatus.QUEUED, created_at=now)

    @property
    def is_terminal(self) -> bool:
        return self.status in _TERMINAL

    def start_processing(self) -> None:
        # PROCESSING -> PROCESSING is allowed: a reclaimed job restarts after a worker crash.
        self._require_not_terminal("start processing")
        self.status = DocumentStatus.PROCESSING

    def complete(self, pages: list[Page], summary: str, now: datetime) -> None:
        if self.status is not DocumentStatus.PROCESSING:
            raise InvalidTransitionError(f"cannot complete a {self.status} document")
        self.status = DocumentStatus.COMPLETED
        self.pages = pages
        self.summary = summary
        self.completed_at = now

    def fail(self, error: str, now: datetime) -> None:
        self._require_not_terminal("fail")
        self.status = DocumentStatus.FAILED
        self.error = error
        self.completed_at = now

    def _require_not_terminal(self, action: str) -> None:
        if self.is_terminal:
            raise InvalidTransitionError(f"cannot {action} a {self.status} document")
