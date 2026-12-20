"""Exceptions that map to HTTP outcomes, kept out of the routers."""

from __future__ import annotations


class AuthRequired(Exception):
    """Raised by the route guard when a visitor has no usable session."""

    def __init__(self, requested_path: str) -> None:
        super().__init__(requested_path)
        self.requested_path = requested_path


class CsrfExpired(Exception):
    """Raised when a state-changing POST carries no valid session token."""

    message = "Your session expired - please try again."


class FormRejected(Exception):
    """Raised when a request body cannot be parsed at all (too large, malformed)."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class UploadRejected(Exception):
    """Raised when an uploaded photo fails validation; nothing is written."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message
