from app.shared.redis_client import build_redis
from app.shared.settings import Settings


def test_socket_timeout_exceeds_the_blocking_read_time() -> None:
    # redis-py defaults to a 5s socket timeout; a 5s XREADGROUP block would race it and
    # can strand a delivered message in the pending list.
    settings = Settings(_env_file=None, worker_block_ms=5000)
    client = build_redis(settings)
    timeout = client.connection_pool.connection_kwargs["socket_timeout"]
    assert timeout > settings.worker_block_ms / 1000
