"""Application-specific exceptions."""


class ResumeAnalyzerError(Exception):
    """Base exception for expected application errors."""


class DocumentValidationError(ResumeAnalyzerError, ValueError):
    """Raised when an uploaded document violates an input constraint."""


class DocumentExtractionError(ResumeAnalyzerError, ValueError):
    """Raised when a valid-looking document cannot yield usable text."""

