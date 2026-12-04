import asyncio
import base64
import logging
from typing import Any

from app.llm.application.errors import LlmError

logger = logging.getLogger(__name__)


class OpenAiLlmClient:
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
        data = base64.b64encode(pdf).decode()
        message = {
            "role": "user",
            "content": [
                {
                    "type": "input_file",
                    "filename": "document.pdf",
                    "file_data": f"data:application/pdf;base64,{data}",
                },
                {"type": "input_text", "text": prompt},
            ],
        }
        return await self._call([message])

    async def _call(self, payload: Any) -> str:
        async with self._semaphore:
            try:
                response = await asyncio.wait_for(
                    self._client.responses.create(model=self._model, input=payload),
                    timeout=self._timeout,
                )
            except TimeoutError:
                raise LlmError("The AI provider timed out") from None
            except Exception as exc:
                logger.exception("OpenAI request failed")
                raise LlmError("The AI provider request failed") from exc
        text = response.output_text
        if not text or not text.strip():
            raise LlmError("The AI provider returned an empty response")
        return str(text)
