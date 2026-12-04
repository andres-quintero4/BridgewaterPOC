class DocumentError(Exception):
    """Base class for document errors. Messages are safe to show to clients."""

    # Transient errors are retried; permanent ones (same input, same failure) are not.
    retryable = True


class InvalidTransitionError(DocumentError):
    """A status change is not allowed by the document lifecycle."""


class InvalidPdfError(DocumentError):
    """Uploaded content is not a PDF."""


class FileTooLargeError(DocumentError):
    """Uploaded file exceeds the size limit."""


class UnsupportedParserError(DocumentError):
    """Requested parser is not available."""

    retryable = False


class DocumentNotFoundError(DocumentError):
    """No document exists for the given id (it may have expired)."""


class ParsingError(DocumentError):
    """A parser could not extract content."""


class UnreadablePdfError(ParsingError):
    """The PDF itself cannot be read, so retrying cannot help."""

    retryable = False


class SummarizationError(DocumentError):
    """The summary could not be generated."""
