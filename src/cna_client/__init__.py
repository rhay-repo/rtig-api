"""CNA Insurance API Client Library."""

from cna_client.appetite import AppetiteClient
from cna_client.auth import CNAAuthClient
from cna_client.builders import BOPQuoteRequestBuilder, WCQuoteRequestBuilder
from cna_client.client import CNAClient
from cna_client.config import CNAConfig, Environment
from cna_client.exceptions import (
    CNAAPIError,
    CNAAuthenticationError,
    CNAClientError,
    CNAReferralError,
    CNARejectionError,
    CNATokenExpiredError,
    CNAValidationError,
)
from cna_client.issuance import IssuanceClient
from cna_client.quotes import QuoteClient
from cna_client.models.issuance import IssuanceResponse, IssuanceStatus
from cna_client.models.response import QuoteResponse, QuoteStatus

__version__ = "0.1.0"
__all__ = [
    # Main clients
    "CNAClient",
    "CNAAuthClient",
    "AppetiteClient",
    "QuoteClient",
    "IssuanceClient",
    # Builders
    "BOPQuoteRequestBuilder",
    "WCQuoteRequestBuilder",
    # Response models
    "QuoteResponse",
    "QuoteStatus",
    "IssuanceResponse",
    "IssuanceStatus",
    # Configuration
    "CNAConfig",
    "Environment",
    # Exceptions
    "CNAClientError",
    "CNAAuthenticationError",
    "CNATokenExpiredError",
    "CNAAPIError",
    "CNAValidationError",
    "CNAReferralError",
    "CNARejectionError",
]
