from typing import Protocol

from app.document.application.ports import Job, JobQueue


class JobHandler(Protocol):
    async def handle(self, job: Job) -> None: ...


class WorkerLoop:
    """One polling step: recover jobs abandoned by crashed workers first, then take new work."""

    def __init__(
        self, queue: JobQueue, handler: JobHandler, claim_idle_ms: int, block_ms: int
    ) -> None:
        self._queue = queue
        self._handler = handler
        self._claim_idle_ms = claim_idle_ms
        self._block_ms = block_ms

    async def run_once(self) -> int:
        handled = 0
        for job in await self._queue.claim_stale(self._claim_idle_ms):
            await self._handler.handle(job)
            handled += 1
        fresh = await self._queue.read(self._block_ms)
        if fresh is not None:
            await self._handler.handle(fresh)
            handled += 1
        return handled
