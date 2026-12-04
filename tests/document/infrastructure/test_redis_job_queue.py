import fakeredis
import pytest

from app.document.infrastructure.redis_job_queue import RedisStreamsJobQueue


@pytest.fixture
def redis():
    return fakeredis.FakeAsyncRedis()


async def make(redis, consumer: str) -> RedisStreamsJobQueue:
    queue = RedisStreamsJobQueue(redis, consumer=consumer)
    await queue.ensure_group()
    return queue


async def test_enqueued_document_is_read_once_with_first_delivery() -> None:
    redis = fakeredis.FakeAsyncRedis()
    queue = await make(redis, "w1")
    await queue.enqueue("d1")
    job = await queue.read(block_ms=10)
    assert job is not None
    assert (job.document_id, job.delivery_count) == ("d1", 1)
    assert await queue.read(block_ms=10) is None


async def test_ensure_group_is_idempotent() -> None:
    redis = fakeredis.FakeAsyncRedis()
    queue = await make(redis, "w1")
    await queue.ensure_group()


async def test_unacked_job_is_reclaimed_by_another_worker_with_incremented_count() -> None:
    redis = fakeredis.FakeAsyncRedis()
    crashed = await make(redis, "w1")
    survivor = await make(redis, "w2")
    await crashed.enqueue("d1")
    await crashed.read(block_ms=10)  # w1 takes it and "crashes" without ack

    jobs = await survivor.claim_stale(min_idle_ms=0)
    assert [(j.document_id, j.delivery_count) for j in jobs] == [("d1", 2)]


async def test_acked_job_is_not_reclaimed() -> None:
    redis = fakeredis.FakeAsyncRedis()
    queue = await make(redis, "w1")
    await queue.enqueue("d1")
    job = await queue.read(block_ms=10)
    assert job is not None
    await queue.ack(job)
    assert await queue.claim_stale(min_idle_ms=0) == []


async def test_recently_read_job_is_not_stolen_before_idle_threshold() -> None:
    redis = fakeredis.FakeAsyncRedis()
    a = await make(redis, "w1")
    b = await make(redis, "w2")
    await a.enqueue("d1")
    await a.read(block_ms=10)
    assert await b.claim_stale(min_idle_ms=60_000) == []


async def test_claim_stale_takes_one_job_at_a_time() -> None:
    # Claiming a batch would start the idle clock on jobs that must wait their turn.
    redis = fakeredis.FakeAsyncRedis()
    a = await make(redis, "w1")
    b = await make(redis, "w2")
    for doc in ("d1", "d2", "d3"):
        await a.enqueue(doc)
    for _ in range(3):
        await a.read(block_ms=10)
    assert len(await b.claim_stale(min_idle_ms=0)) == 1
