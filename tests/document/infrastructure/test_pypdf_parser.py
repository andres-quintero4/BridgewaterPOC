import pytest

from app.document.domain.errors import UnreadablePdfError
from app.document.infrastructure.pypdf_parser import PyPdfParser
from tests.pdf_fixtures import blank_pdf, text_pdf


async def test_extracts_text_page_by_page_with_one_based_numbers() -> None:
    parsed = await PyPdfParser().parse(text_pdf(["Hello one", "Hello two"]))
    assert [(p.page_number, p.format) for p in parsed.pages] == [(1, "text"), (2, "text")]
    assert "Hello one" in parsed.pages[0].content
    assert "Hello two" in parsed.pages[1].content


async def test_blank_page_yields_empty_content_but_keeps_its_number() -> None:
    parsed = await PyPdfParser().parse(blank_pdf())
    assert len(parsed.pages) == 1
    assert parsed.pages[0].page_number == 1
    assert parsed.pages[0].content.strip() == ""


async def test_corrupt_pdf_raises_parsing_error_with_safe_message() -> None:
    with pytest.raises(UnreadablePdfError) as info:
        await PyPdfParser().parse(b"%PDF-1.4 this is garbage")
    assert "garbage" not in str(info.value)
