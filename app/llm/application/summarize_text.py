import asyncio

from app.llm.application.ports import LlmClient
from app.llm.domain.chunking import split_text

_SUMMARY_PROMPT = (
    "Summarize the following document in a concise, factual summary of one to three paragraphs. "
    "Do not add information that is not in the text.\n\n---\n{text}"
)
_COMBINE_PROMPT = (
    "The following are partial summaries of consecutive parts of one document. "
    "Combine them into a single concise, factual summary of the whole document.\n\n---\n{text}"
)


class SummarizeText:
    """One summary per document; long text is summarized per chunk, then combined once."""

    def __init__(self, client: LlmClient, max_chars: int) -> None:
        self._client = client
        self._max_chars = max_chars

    async def summarize(self, text: str) -> str:
        chunks = split_text(text, self._max_chars)
        if len(chunks) == 1:
            return await self._client.generate(_SUMMARY_PROMPT.format(text=text))
        partials = await asyncio.gather(
            *(self._client.generate(_SUMMARY_PROMPT.format(text=chunk)) for chunk in chunks)
        )
        return await self._client.generate(_COMBINE_PROMPT.format(text="\n\n".join(partials)))
