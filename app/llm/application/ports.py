from typing import Protocol


class LlmClient(Protocol):
    async def generate(self, prompt: str) -> str: ...

    async def generate_from_pdf(self, prompt: str, pdf: bytes) -> str: ...
