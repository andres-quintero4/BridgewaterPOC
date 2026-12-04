import logging
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import FastAPI, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import JSONResponse

from app.document.application.get_document import GetDocument
from app.document.application.upload_documents import UploadDocuments, UploadedFile
from app.document.domain.errors import (
    DocumentNotFoundError,
    FileTooLargeError,
    InvalidPdfError,
    UnsupportedParserError,
)
from app.document.presentation.body_limit import BodyLimitMiddleware
from app.document.presentation.schemas import (
    DocumentOut,
    UploadResponse,
    to_document_out,
    to_uploaded,
)

logger = logging.getLogger(__name__)

_MULTIPART_OVERHEAD_BYTES = 1024 * 1024

_STATUS_BY_ERROR: dict[type[Exception], int] = {
    InvalidPdfError: 400,
    UnsupportedParserError: 400,
    FileTooLargeError: 413,
    DocumentNotFoundError: 404,
}


@dataclass(frozen=True)
class ApiDeps:
    upload: UploadDocuments
    get: GetDocument
    check_ready: Callable[[], Awaitable[bool]]
    max_bytes: int
    max_files: int


def _safe_filename(name: str | None) -> str:
    # Only used as metadata, never as a path; still drop directories and cap the length.
    base = (name or "document.pdf").replace("\\", "/").rsplit("/", 1)[-1]
    return base[:255] or "document.pdf"


def create_app(deps: ApiDeps) -> FastAPI:
    app = FastAPI(title="Document Processing API")
    # Whole-request cap: every allowed file at the size limit plus multipart overhead.
    app.add_middleware(
        BodyLimitMiddleware, max_bytes=deps.max_files * deps.max_bytes + _MULTIPART_OVERHEAD_BYTES
    )

    def register(error: type[Exception], status: int) -> None:
        async def handler(_: Request, exc: Exception) -> JSONResponse:
            return JSONResponse(status_code=status, content={"detail": str(exc)})

        app.add_exception_handler(error, handler)

    for error, status in _STATUS_BY_ERROR.items():
        register(error, status)

    @app.post("/api/v1/documents", status_code=202, response_model=UploadResponse)
    async def upload_documents(
        files: Annotated[list[UploadFile], File()],
        parser: Annotated[str, Form()] = "pypdf",
    ) -> UploadResponse:
        if len(files) > deps.max_files:
            raise HTTPException(400, f"At most {deps.max_files} files per request")
        # Read one byte past the limit so oversized files are detected without loading them fully.
        uploaded = [
            UploadedFile(_safe_filename(f.filename), await f.read(deps.max_bytes + 1))
            for f in files
        ]
        documents = await deps.upload.execute(uploaded, parser)
        return UploadResponse(documents=[to_uploaded(d) for d in documents])

    @app.get("/api/v1/documents/{document_id}", response_model=DocumentOut)
    async def get_document(document_id: str) -> DocumentOut:
        return to_document_out(await deps.get.execute(document_id))

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/ready")
    async def ready() -> JSONResponse:
        try:
            ok = await deps.check_ready()
        except Exception:
            logger.exception("Readiness check failed")
            ok = False
        return JSONResponse(
            status_code=200 if ok else 503, content={"status": "ready" if ok else "unavailable"}
        )

    return app
