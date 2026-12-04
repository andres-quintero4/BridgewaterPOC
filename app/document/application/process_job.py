import asyncio
import logging
from collections.abc import Callable
from datetime import datetime

from app.document.application.ports import DocumentRepository, Job, JobQueue
from app.document.application.process_document import ProcessDocument
from app.document.domain.errors import DocumentError, DocumentNotFoundError

UNEXPECTED_ERROR = "Unexpected processing error"
TIMEOUT_ERROR = "Processing timed out"
REPEATED_FAILURE_ERROR = "Processing failed repeatedly"

logger = logging.getLogger(__name__)


class ProcessJob:
    """Delivery policy: ack on success, leave pending for retry, fail after max_attempts."""

    def __init__(
        self,
        process: ProcessDocument,
        repository: DocumentRepository,
        queue: JobQueue,
        max_attempts: int,
        job_timeout_seconds: float,
        now: Callable[[], datetime],
    ) -> None:
        self._process = process
        self._repository = repository
        self._queue = queue
        self._max_attempts = max_attempts
        self._job_timeout = job_timeout_seconds
        self._now = now

    async def handle(self, job: Job) -> None:
        if job.delivery_count > self._max_attempts:
            # Earlier deliveries never reported back (e.g. the worker was killed mid-job).
            logger.error("Job %s exceeded %d attempts", job.message_id, self._max_attempts)
            await self._mark_failed(job.document_id, REPEATED_FAILURE_ERROR)
            await self._queue.ack(job)
            return
        try:
            await asyncio.wait_for(self._process.execute(job.document_id), self._job_timeout)
        except DocumentNotFoundError:
            logger.warning("Dropping job for missing document %s", job.document_id)
        except Exception as exc:
            logger.exception("Job %s failed (attempt %d)", job.message_id, job.delivery_count)
            if job.delivery_count < self._max_attempts and self._is_retryable(exc):
                return  # stays pending; another delivery will retry it
            await self._mark_failed(job.document_id, self._safe_message(exc))
        await self._queue.ack(job)

    @staticmethod
    def _is_retryable(exc: Exception) -> bool:
        return not isinstance(exc, DocumentError) or exc.retryable

    @staticmethod
    def _safe_message(exc: Exception) -> str:
        if isinstance(exc, TimeoutError):
            return TIMEOUT_ERROR
        return str(exc) if isinstance(exc, DocumentError) else UNEXPECTED_ERROR

    async def _mark_failed(self, document_id: str, message: str) -> None:
        document = await self._repository.get(document_id)
        if document is None or document.is_terminal:
            return
        document.fail(error=message, now=self._now())
        await self._repository.save(document)
