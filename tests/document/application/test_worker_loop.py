from app.document.application.ports import Job
from app.document.application.worker_loop import WorkerLoop


class ScriptedQueue:
    def __init__(self, stale: list[Job], fresh: list[Job]) -> None:
        self.stale, self.fresh = stale, fresh
        self.claim_args: list[int] = []

    async def claim_stale(self, min_idle_ms: int) -> list[Job]:
        self.claim_args.append(min_idle_ms)
        out, self.stale = self.stale, []
        return out

    async def read(self, block_ms: int) -> Job | None:
        return self.fresh.pop(0) if self.fresh else None


class Recorder:
    def __init__(self) -> None:
        self.handled: list[Job] = []

    async def handle(self, job: Job) -> None:
        self.handled.append(job)


async def test_run_once_handles_reclaimed_jobs_before_new_ones() -> None:
    stale, fresh = Job("1", "a", 2), Job("2", "b", 1)
    handler = Recorder()
    loop = WorkerLoop(ScriptedQueue([stale], [fresh]), handler, claim_idle_ms=500, block_ms=10)
    assert await loop.run_once() == 2
    assert handler.handled == [stale, fresh]


async def test_run_once_returns_zero_when_idle() -> None:
    queue = ScriptedQueue([], [])
    loop = WorkerLoop(queue, Recorder(), claim_idle_ms=500, block_ms=10)
    assert await loop.run_once() == 0
    assert queue.claim_args == [500]
