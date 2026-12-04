import pytest

from app.document.domain.errors import ParsingError
from app.document.infrastructure.gemini_parser import GeminiPdfParser
from app.llm.application.errors import LlmError


class FakeLlm:
    def __init__(self, output: str = "", error: Exception | None = None) -> None:
        self.output, self.error = output, error
        self.pdfs: list[bytes] = []

    async def generate(self, prompt: str) -> str:
        raise AssertionError("not used")

    async def generate_from_pdf(self, prompt: str, pdf: bytes) -> str:
        self.pdfs.append(pdf)
        if self.error:
            raise self.error
        return self.output


async def test_splits_markdown_output_into_pages_on_markers() -> None:
    llm = FakeLlm("<<<PAGE 1>>>\n# One\ntext\n<<<PAGE 2>>>\n## Two")
    parsed = await GeminiPdfParser(llm).parse(b"%PDF-x")
    assert [(p.page_number, p.content, p.format) for p in parsed.pages] == [
        (1, "# One\ntext", "markdown"),
        (2, "## Two", "markdown"),
    ]
    assert llm.pdfs == [b"%PDF-x"]


async def test_output_without_markers_becomes_a_single_page() -> None:
    parsed = await GeminiPdfParser(FakeLlm("# Only\nbody")).parse(b"%PDF-x")
    assert [(p.page_number, p.content) for p in parsed.pages] == [(1, "# Only\nbody")]


async def test_empty_output_is_a_parsing_error() -> None:
    with pytest.raises(ParsingError):
        await GeminiPdfParser(FakeLlm("  \n")).parse(b"%PDF-x")


async def test_llm_failure_becomes_a_parsing_error() -> None:
    with pytest.raises(ParsingError):
        await GeminiPdfParser(FakeLlm(error=LlmError("timed out"))).parse(b"%PDF-x")
