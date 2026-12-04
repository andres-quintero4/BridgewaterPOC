from dataclasses import dataclass
from typing import Literal

PageFormat = Literal["text", "markdown"]


@dataclass(frozen=True)
class Page:
    page_number: int
    content: str
    format: PageFormat
