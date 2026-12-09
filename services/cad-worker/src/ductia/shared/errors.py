"""Pure Python base exception hierarchy shared across Ductia modules."""


class DuctiaError(Exception):
    """Base exception for all domain and application errors in Ductia."""


class CadValidationError(DuctiaError):
    """Raised when a CAD input violates security, format, or domain invariants."""


class CadReadError(DuctiaError):
    """Raised when a CAD file cannot be parsed or read reliably."""
