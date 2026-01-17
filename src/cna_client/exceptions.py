"""Custom exceptions for CNA API client."""


class CNAClientError(Exception):
    """Base exception for CNA client errors."""

    pass


class CNAAuthenticationError(CNAClientError):
    """Raised when authentication fails."""

    pass


class CNATokenExpiredError(CNAAuthenticationError):
    """Raised when the access token has expired."""

    pass


class CNAAPIError(CNAClientError):
    """Raised when the API returns an error response."""

    def __init__(self, message: str, status_code: int = None, response_body: dict = None):
        super().__init__(message)
        self.status_code = status_code
        self.response_body = response_body


class CNAValidationError(CNAAPIError):
    """Raised when the API returns validation errors."""

    pass


class CNAReferralError(CNAAPIError):
    """Raised when a quote is referred for underwriting review."""

    pass


class CNARejectionError(CNAAPIError):
    """Raised when a quote is rejected/declined."""

    pass
