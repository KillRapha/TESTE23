from __future__ import annotations


class DomainError(Exception):
    def __init__(self, message: str, *, code: str = "domain_error") -> None:
        super().__init__(message)
        self.message = message
        self.code = code


class NotFoundError(DomainError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="not_found")


class ConflictError(DomainError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="conflict")


class InvalidFileError(DomainError):
    def __init__(self, message: str) -> None:
        super().__init__(message, code="invalid_file")
