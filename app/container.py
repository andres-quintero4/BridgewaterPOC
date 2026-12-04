"""Composition root: the only place concrete adapters are wired to ports."""

import uuid
from datetime import UTC, datetime

from google import genai
from openai import AsyncOpenAI
from redis.asyncio import Redis

from app.document.application.get_document import GetDocument
from app.document.application.ports import DocumentParser
from app.document.application.process_document import ProcessDocument
from app.document.application.process_job import ProcessJob
from app.document.application.upload_documents import UploadDocuments
from app.document.application.worker_loop import WorkerLoop
from app.document.infrastructure.llm_pdf_parser import LlmPdfParser
from app.document.infrastructure.pypdf_parser import PyPdfParser
from app.document.infrastructure.redis_job_queue import RedisStreamsJobQueue
from app.document.infrastructure.redis_pdf_store import RedisPdfStore
from app.document.infrastructure.redis_repository import RedisDocumentRepository
from app.document.presentation.api import ApiDeps
from app.llm.application.summarize_text import SummarizeText
from app.llm.infrastructure.gemini_client import GeminiLlmClient
from app.llm.infrastructure.openai_client import OpenAiLlmClient
from app.shared.settings import Settings


def enabled_parsers(settings: Settings) -> set[str]:
    parsers = {"pypdf", "gemini"}
    if settings.openai_api_key:
        parsers.add("openai")
    return parsers


def _now() -> datetime:
    return datetime.now(UTC)


def _new_id() -> str:
    return uuid.uuid4().hex


def build_api_deps(settings: Settings, redis: Redis) -> ApiDeps:
    upload = UploadDocuments(
        RedisDocumentRepository(redis, settings.result_ttl_seconds),
        RedisPdfStore(redis, settings.result_ttl_seconds),
        RedisStreamsJobQueue(redis, consumer="api"),
        parsers=enabled_parsers(settings),
        max_bytes=settings.max_upload_bytes,
        now=_now,
        new_id=_new_id,
    )

    async def check_ready() -> bool:
        return bool(await redis.ping())

    return ApiDeps(
        upload=upload,
        get=GetDocument(RedisDocumentRepository(redis, settings.result_ttl_seconds)),
        check_ready=check_ready,
        max_bytes=settings.max_upload_bytes,
        max_files=settings.max_files_per_request,
    )


def build_worker(
    settings: Settings, redis: Redis, consumer: str
) -> tuple[WorkerLoop, RedisStreamsJobQueue]:
    if not settings.gemini_api_key:
        raise RuntimeError("GEMINI_API_KEY is required to run the worker")
    llm = GeminiLlmClient(
        genai.Client(api_key=settings.gemini_api_key),
        model=settings.gemini_model,
        timeout_seconds=settings.gemini_timeout_seconds,
        max_concurrency=settings.ai_max_concurrency,
    )
    parsers: dict[str, DocumentParser] = {"pypdf": PyPdfParser(), "gemini": LlmPdfParser(llm)}
    if settings.openai_api_key:
        openai_llm = OpenAiLlmClient(
            AsyncOpenAI(api_key=settings.openai_api_key),
            model=settings.openai_model,
            timeout_seconds=settings.openai_timeout_seconds,
            max_concurrency=settings.ai_max_concurrency,
        )
        parsers["openai"] = LlmPdfParser(openai_llm)
    repository = RedisDocumentRepository(redis, settings.result_ttl_seconds)
    queue = RedisStreamsJobQueue(redis, consumer=consumer)
    process = ProcessDocument(
        repository,
        RedisPdfStore(redis, settings.result_ttl_seconds),
        parsers=parsers,
        summarizer=SummarizeText(llm, settings.summary_max_chars),
        now=_now,
    )
    handler = ProcessJob(
        process, repository, queue, settings.max_attempts, settings.job_timeout_seconds, _now
    )
    return WorkerLoop(queue, handler, settings.claim_idle_ms, settings.worker_block_ms), queue
