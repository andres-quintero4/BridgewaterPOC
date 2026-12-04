import asyncio
import logging
from typing import Any

from google.genai import types

from app.llm.application.errors import LlmError

logger = logging.getLogger(__name__)


class GeminiLlmClient:
    def __init__(
        self, client: Any, model: str, timeout_seconds: float, max_concurrency: int
    ) -> None:
        self._client = client
        self._model = model
        self._timeout = timeout_seconds
        self._semaphore = asyncio.Semaphore(max_concurrency)

    async def generate(self, prompt: str) -> str:
        return await self._call(prompt)

    async def generate_from_pdf(self, prompt: str, pdf: bytes) -> str:
        part = types.Part.from_bytes(data=pdf, mime_type="application/pdf")
        return await self._call([part, prompt])

    async def _call(self, contents: Any) -> str:
        async with self._semaphore:
            try:
                response = await asyncio.wait_for(
                    self._client.aio.models.generate_content(model=self._model, contents=contents),
                    timeout=self._timeout,
                )
            except TimeoutError:
                raise LlmError("The AI provider timed out") from None
            except Exception as exc:
                logger.exception("Gemini request failed")
                raise LlmError("The AI provider request failed") from exc
        text = response.text
        if not text or not text.strip():
            raise LlmError("The AI provider returned an empty response")
        return str(text)
