"""Custom exception classes for the AskNova application."""


class NotFoundError(Exception):
    """Raised when a requested resource is not found."""

    def __init__(self, detail: str = "Resource not found"):
        self.detail = detail
        super().__init__(detail)


class ValidationError(Exception):
    """Raised when input validation fails."""

    def __init__(self, detail: str = "Validation error"):
        self.detail = detail
        super().__init__(detail)


class FileProcessingError(Exception):
    """Raised when file processing (parsing, indexing) fails."""

    def __init__(self, detail: str = "File processing error"):
        self.detail = detail
        super().__init__(detail)


class LLMError(Exception):
    """Raised when an LLM provider call fails."""

    def __init__(self, detail: str = "LLM provider error"):
        self.detail = detail
        super().__init__(detail)


class RateLimitError(Exception):
    """Raised when the rate limit is exceeded."""

    def __init__(self, detail: str = "Rate limit exceeded"):
        self.detail = detail
        super().__init__(detail)


__all__ = [
    "NotFoundError",
    "ValidationError",
    "FileProcessingError",
    "LLMError",
    "RateLimitError",
]
