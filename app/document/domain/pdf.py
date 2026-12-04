from app.document.domain.errors import FileTooLargeError, InvalidPdfError

PDF_MAGIC = b"%PDF-"


def validate_pdf(content: bytes, max_bytes: int) -> None:
    """Check content, not the client-supplied filename or content type."""
    if len(content) > max_bytes:
        raise FileTooLargeError(f"File exceeds the {max_bytes} byte limit")
    if not content.startswith(PDF_MAGIC):
        raise InvalidPdfError("File is not a valid PDF")
