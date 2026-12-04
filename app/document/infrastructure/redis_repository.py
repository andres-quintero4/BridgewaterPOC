import json
from datetime import datetime

from redis.asyncio import Redis

from app.document.domain.document import Document
from app.document.domain.page import Page
from app.document.domain.status import DocumentStatus
from app.shared.redis_codec import to_str


class RedisDocumentRepository:
    """One hash per document: doc:{id}. Fields are only ever added by lifecycle transitions."""

    def __init__(self, redis: Redis, ttl_seconds: int) -> None:
        self._redis = redis
        self._ttl = ttl_seconds

    async def save(self, document: Document) -> None:
        fields: dict[str, str] = {
            "filename": document.filename,
            "parser": document.parser,
            "status": document.status.value,
            "created_at": document.created_at.isoformat(),
        }
        if document.completed_at is not None:
            fields["completed_at"] = document.completed_at.isoformat()
        if document.pages is not None:
            fields["pages"] = json.dumps(
                [
                    {"page_number": p.page_number, "content": p.content, "format": p.format}
                    for p in document.pages
                ]
            )
        if document.summary is not None:
            fields["summary"] = document.summary
        if document.error is not None:
            fields["error"] = document.error

        key = f"doc:{document.document_id}"
        async with self._redis.pipeline(transaction=True) as pipe:
            pipe.hset(key, mapping=fields)  # type: ignore[arg-type]  # redis-py key type is invariant
            pipe.expire(key, self._ttl)
            await pipe.execute()

    async def get(self, document_id: str) -> Document | None:
        raw = await self._redis.hgetall(f"doc:{document_id}")
        if not raw:
            return None
        data = {to_str(k): to_str(v) for k, v in raw.items()}
        pages = None
        if "pages" in data:
            pages = [Page(**p) for p in json.loads(data["pages"])]
        return Document(
            document_id=document_id,
            filename=data["filename"],
            parser=data["parser"],
            status=DocumentStatus(data["status"]),
            created_at=datetime.fromisoformat(data["created_at"]),
            completed_at=(
                datetime.fromisoformat(data["completed_at"]) if "completed_at" in data else None
            ),
            pages=pages,
            summary=data.get("summary"),
            error=data.get("error"),
        )
