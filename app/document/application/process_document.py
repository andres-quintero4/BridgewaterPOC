from collections.abc import Callable, Mapping
from datetime import datetime

from app.document.application.ports import (
    DocumentParser,
    DocumentRepository,
    PdfStore,
    Summarizer,
)
from app.document.domain.errors import (
    DocumentError,
    DocumentNotFoundError,
    SummarizationError,
    UnsupportedParserError,
)

NO_TEXT_SUMMARY = "No text content could be extracted from this document."


class ProcessDocument:
    def __init__(
        self,
        repository: DocumentRepository,
        pdf_store: PdfStore,
        parsers: Mapping[str, DocumentParser],
        summarizer: Summarizer,
        now: Callable[[], datetime],
    ) -> None:
        self._repository = repository
        self._pdf_store = pdf_store
        self._parsers = parsers
        self._summarizer = summarizer
        self._now = now

    async def execute(self, document_id: str) -> None:
        document = await self._repository.get(document_id)
        if document is None:
            raise DocumentNotFoundError("Document not found")
        if document.is_terminal:
            return  # at-least-once delivery: a redelivered finished job is a no-op

        document.start_processing()
        await self._repository.save(document)

        parser = self._parsers.get(document.parser)
        if parser is None:
            raise UnsupportedParserError(f"Unsupported parser '{document.parser}'")
        pdf = await self._pdf_store.load(document_id)
        if pdf is None:
            raise DocumentError("Source file is no longer available")

        parsed = await parser.parse(pdf)
        text = "\n\n".join(p.content for p in parsed.pages if p.content.strip())
        summary = await self._summarize(text)

        document.complete(pages=parsed.pages, summary=summary, now=self._now())
        await self._repository.save(document)

    async def _summarize(self, text: str) -> str:
        if not text:
            return NO_TEXT_SUMMARY
        try:
            return await self._summarizer.summarize(text)
        except Exception as exc:
            raise SummarizationError("Summary could not be generated") from exc
