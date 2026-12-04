from redis.asyncio import Redis


class RedisPdfStore:
    """PDF bytes live in Redis so API and workers need no shared volume."""

    def __init__(self, redis: Redis, ttl_seconds: int) -> None:
        self._redis = redis
        self._ttl = ttl_seconds

    async def save(self, document_id: str, content: bytes) -> None:
        await self._redis.set(f"doc:{document_id}:pdf", content, ex=self._ttl)

    async def load(self, document_id: str) -> bytes | None:
        value = await self._redis.get(f"doc:{document_id}:pdf")
        if value is None:
            return None
        return value if isinstance(value, bytes) else value.encode()
