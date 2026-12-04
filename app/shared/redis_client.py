from redis.asyncio import Redis

from app.shared.settings import Settings

# Headroom over the blocking read so the client never times out before the server replies.
_SOCKET_TIMEOUT_MARGIN_SECONDS = 10


def build_redis(settings: Settings) -> Redis:
    return Redis.from_url(
        settings.redis_url,
        socket_timeout=settings.worker_block_ms / 1000 + _SOCKET_TIMEOUT_MARGIN_SECONDS,
    )
