import asyncio
from io import BytesIO

from pypdf import PdfReader

from app.document.domain.errors import UnreadablePdfError
from app.document.domain.page import Page
from app.document.domain.parsed import ParsedDocument


class PyPdfParser:
    async def parse(self, pdf: bytes) -> ParsedDocument:
        try:
            pages = await asyncio.to_thread(self._extract, pdf)
        except Exception as exc:
            # Chain the cause for logs; the message stays safe to return to clients.
            raise UnreadablePdfError("Could not read the PDF") from exc
        return ParsedDocument(pages=pages)

    @staticmethod
    def _extract(pdf: bytes) -> list[Page]:
        reader = PdfReader(BytesIO(pdf))
        return [
            Page(page_number=number, content=page.extract_text() or "", format="text")
            for number, page in enumerate(reader.pages, start=1)
        ]
