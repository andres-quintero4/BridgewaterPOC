import asyncio
import logging
import os
import signal
import socket

from app.container import build_worker
from app.shared.redis_client import build_redis
from app.shared.settings import Settings

logger = logging.getLogger(__name__)


async def run() -> None:
    settings = Settings()
    redis = build_redis(settings)
    consumer = f"{socket.gethostname()}-{os.getpid()}"
    loop_step, queue = build_worker(settings, redis, consumer)
    await queue.ensure_group()

    stop = asyncio.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(sig, stop.set)

    logger.info("Worker %s started", consumer)
    while not stop.is_set():
        try:
            await loop_step.run_once()
        except Exception:
            logger.exception("Worker loop error; retrying")
            await asyncio.sleep(1)
    await redis.aclose()
    logger.info("Worker %s stopped", consumer)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
    asyncio.run(run())


if __name__ == "__main__":
    main()
