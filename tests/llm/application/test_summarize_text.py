from app.llm.application.summarize_text import SummarizeText


class RecordingClient:
    def __init__(self) -> None:
        self.prompts: list[str] = []

    async def generate(self, prompt: str) -> str:
        self.prompts.append(prompt)
        return f"S{len(self.prompts)}"

    async def generate_from_pdf(self, prompt: str, pdf: bytes) -> str:
        raise AssertionError("not used for summarization")


async def test_short_text_is_summarized_with_a_single_call() -> None:
    client = RecordingClient()
    result = await SummarizeText(client, max_chars=100).summarize("short document")
    assert result == "S1"
    assert len(client.prompts) == 1
    assert "short document" in client.prompts[0]


async def test_long_text_is_summarized_per_chunk_then_combined_into_one_summary() -> None:
    client = RecordingClient()
    text = "\n\n".join(["a" * 40, "b" * 40, "c" * 40])
    result = await SummarizeText(client, max_chars=50).summarize(text)
    # 3 chunk summaries (S1..S3) + 1 combine call whose prompt contains all partial summaries.
    assert len(client.prompts) == 4
    assert all(s in client.prompts[3] for s in ("S1", "S2", "S3"))
    assert result == "S4"
