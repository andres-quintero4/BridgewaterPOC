from dataclasses import dataclass

from app.document.domain.page import Page


@dataclass(frozen=True)
class ParsedDocument:
    pages: list[Page]
