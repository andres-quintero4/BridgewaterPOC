from typing import Any

from redis.asyncio import Redis
from redis.exceptions import ResponseError

from app.document.application.ports import Job
from app.shared.redis_codec import to_str

STREAM = "documents:jobs"
GROUP = "workers"
_CLAIM_BATCH = 1


class RedisStreamsJobQueue:
    def __init__(
        self, redis: Redis, consumer: str, stream: str = STREAM, group: str = GROUP
    ) -> None:
        self._redis = redis
        self._consumer = consumer
        self._stream = stream
        self._group = group

    async def ensure_group(self) -> None:
        try:
            await self._redis.xgroup_create(self._stream, self._group, id="0", mkstream=True)
        except ResponseError as exc:
            if "BUSYGROUP" not in str(exc):
                raise

    async def enqueue(self, document_id: str) -> None:
        await self._redis.xadd(self._stream, {"document_id": document_id})

    async def read(self, block_ms: int) -> Job | None:
        response: Any = await self._redis.xreadgroup(
            self._group, self._consumer, {self._stream: ">"}, count=1, block=block_ms
        )
        if not response:
            return None
        message_id, fields = response[0][1][0]
        return Job(to_str(message_id), to_str(fields[b"document_id"]), delivery_count=1)

    async def claim_stale(self, min_idle_ms: int) -> list[Job]:
        """Take over messages another consumer read but never acked (e.g. it crashed)."""
        result: Any = await self._redis.xautoclaim(
            self._stream,
            self._group,
            self._consumer,
            min_idle_time=min_idle_ms,
            start_id="0-0",
            count=_CLAIM_BATCH,
        )
        jobs: list[Job] = []
        for message_id, fields in result[1]:
            if not fields:  # entry was trimmed or deleted; nothing left to process
                await self._redis.xack(self._stream, self._group, message_id)
                continue
            pending: Any = await self._redis.xpending_range(
                self._stream, self._group, min=message_id, max=message_id, count=1
            )
            delivered = int(pending[0]["times_delivered"]) if pending else 1
            jobs.append(Job(to_str(message_id), to_str(fields[b"document_id"]), delivered))
        return jobs

    async def ack(self, job: Job) -> None:
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.xack(self._stream, self._group, job.message_id)
            pipe.xdel(self._stream, job.message_id)
            await pipe.execute()
