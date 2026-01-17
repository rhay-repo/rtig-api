"""Main CNA API client facade."""

from typing import Optional

import httpx

from cna_client.appetite import AppetiteClient
from cna_client.auth import CNAAuthClient
from cna_client.config import CNAConfig
from cna_client.issuance import IssuanceClient
from cna_client.quotes import QuoteClient


class CNAClient:
    """
    Unified client for CNA Insurance Small Business APIs.

    Provides access to all CNA API services through a single interface.

    Example:
        >>> with CNAClient.from_env() as client:
        ...     # Check appetite
        ...     results = client.appetite.search_classifications("pet store")
        ...     for c in results.classifications:
        ...         print(f"{c.sic_code}: {c.description}")
        ...
        ...     # Get underwriting questions
        ...     questions = client.appetite.get_underwriting_questions("56990_53")
        ...
        ...     # Submit BOP quote
        ...     request = BOPQuoteRequestBuilder()...build()
        ...     response = client.quotes.submit_bop_quote(request)
        ...     if response.is_success:
        ...         print(f"Quote #{response.quote_number}: ${response.total_premium}")
        ...
        ...     # Issue policy from successful quote
        ...     issuance = client.issuance.issue_policy(
        ...         request, branch_code="010", agent_id="123456"
        ...     )
        ...     if issuance.is_success:
        ...         print(f"Policy #{issuance.policy_number} issued!")
    """

    def __init__(
        self,
        config: CNAConfig,
        http_client: Optional[httpx.Client] = None,
    ):
        """
        Initialize the CNA client.

        Args:
            config: CNA API configuration.
            http_client: Optional shared HTTP client.
        """
        self.config = config
        # Use more granular timeout: 10s connect, 120s read, 30s write, 10s pool
        if http_client is None:
            timeout = httpx.Timeout(10.0, read=120.0, write=30.0, pool=10.0)
            self._http_client = httpx.Client(timeout=timeout)
        else:
            self._http_client = http_client
        self._owns_client = http_client is None

        # Initialize auth client
        self.auth = CNAAuthClient(config, self._http_client)

        # Initialize sub-clients (sharing HTTP client for connection pooling)
        self.appetite = AppetiteClient(config, self.auth, self._http_client)
        self.quotes = QuoteClient(config, self.auth, self._http_client)
        self.issuance = IssuanceClient(config, self.auth, self._http_client)

    @classmethod
    def from_env(cls, environment: Optional[str] = None) -> "CNAClient":
        """
        Create a client using environment variables for configuration.

        Args:
            environment: Override environment ('pre-production' or 'production').

        Returns:
            Configured CNAClient instance.
        """
        config = CNAConfig.from_env(environment)
        return cls(config)

    def close(self) -> None:
        """Close the HTTP client and release resources."""
        self.issuance.close()
        self.quotes.close()
        self.appetite.close()
        self.auth.close()
        if self._owns_client:
            self._http_client.close()

    def __enter__(self) -> "CNAClient":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit."""
        self.close()
