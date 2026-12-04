import re

from app.document.domain.errors import ParsingError
from app.document.domain.page import Page
from app.document.domain.parsed import ParsedDocument
from app.llm.application.errors import LlmError
from app.llm.application.ports import LlmClient

_PROMPT = (
    "Convert this PDF to Markdown, preserving headings, lists and tables. "
    "Begin each page with a line containing exactly <<<PAGE n>>> where n is the page number "
    "(starting at 1). Output only the Markdown."
)
_MARKER = re.compile(r"^<<<PAGE (\d+)>>>[ \t]*$", re.MULTILINE)


class GeminiPdfParser:
    def __init__(self, llm: LlmClient) -> None:
        self._llm = llm

    async def parse(self, pdf: bytes) -> ParsedDocument:
        try:
            output = await self._llm.generate_from_pdf(_PROMPT, pdf)
        except LlmError as exc:
            raise ParsingError("The AI parser could not process the PDF") from exc
        if not output.strip():
            raise ParsingError("The AI parser returned no content")

        parts = _MARKER.split(output)
        if len(parts) == 1:  # the model ignored the page markers; keep the content as one page
            return ParsedDocument([Page(1, output.strip(), "markdown")])
        pages = [
            Page(int(number), text.strip(), "markdown")
            for number, text in zip(parts[1::2], parts[2::2], strict=True)
        ]
        return ParsedDocument(pages)
