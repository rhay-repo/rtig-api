"""Quote API client for CNA Insurance."""

from typing import Optional, Union

import httpx

from cna_client.auth import CNAAuthClient
from cna_client.config import CNAConfig
from cna_client.exceptions import (
    CNAAPIError,
    CNAReferralError,
    CNARejectionError,
    CNAValidationError,
)
from cna_client.logging import get_logger
from cna_client.models.quote import QuoteRequest
from cna_client.models.response import QuoteResponse, QuoteStatus

logger = get_logger("quotes")


class QuoteClient:
    """
    Client for CNA Quote API.

    Handles submission of BOP and WC quote requests and parsing of responses.

    Example:
        >>> config = CNAConfig.from_env()
        >>> auth = CNAAuthClient(config)
        >>> quotes = QuoteClient(config, auth)
        >>>
        >>> # Build a quote request
        >>> request = BOPQuoteRequestBuilder()...build()
        >>>
        >>> # Submit the quote
        >>> response = quotes.submit_quote(request)
        >>> if response.is_success:
        ...     print(f"Quote #{response.quote_number}: ${response.total_premium}")
        >>> elif response.is_referral:
        ...     print(f"Referred: {response.get_referral_messages()}")
    """

    def __init__(
        self,
        config: CNAConfig,
        auth: CNAAuthClient,
        http_client: Optional[httpx.Client] = None,
    ):
        """
        Initialize the Quote client.

        Args:
            config: CNA API configuration.
            auth: Authentication client for obtaining tokens.
            http_client: Optional HTTP client (shared with other clients).
        """
        self.config = config
        self.auth = auth
        self._http_client = http_client
        self._owns_client = http_client is None

    @property
    def http_client(self) -> httpx.Client:
        """Get or create the HTTP client."""
        if self._http_client is None:
            self._http_client = httpx.Client(timeout=60.0)  # Longer timeout for quotes
        return self._http_client

    @property
    def quote_url(self) -> str:
        """Get the quote submission endpoint URL."""
        return f"{self.config.base_url}/policy/small-business/quotes"

    def _make_request(
        self,
        data: dict,
        endpoint: Optional[str] = None,
    ) -> tuple[dict, int]:
        """
        Make an authenticated POST request to the Quote API.

        Args:
            data: Request body as dictionary.
            endpoint: Optional endpoint override.

        Returns:
            Tuple of (response_data, http_status_code).

        Raises:
            CNAAPIError: If the request fails at the network level.
        """
        url = endpoint or self.quote_url
        headers = self.auth.get_auth_headers()

        logger.debug("POST %s", url)
        logger.debug("Request body keys: %s", list(data.keys()))

        try:
            response = self.http_client.post(url, headers=headers, json=data)
        except httpx.RequestError as e:
            logger.error("Network error: %s", e)
            raise CNAAPIError(f"Network error: {e}")

        # Handle 401 with token refresh
        if response.status_code == 401:
            logger.info("Got 401, refreshing token and retrying...")
            headers = self.auth.get_auth_headers(force_refresh=True)
            try:
                response = self.http_client.post(url, headers=headers, json=data)
            except httpx.RequestError as e:
                logger.error("Network error on retry: %s", e)
                raise CNAAPIError(f"Network error: {e}")

        # Parse response
        try:
            response_data = response.json()
        except ValueError:
            response_data = {"error": response.text or "Unknown error"}

        logger.debug("Response status: %d", response.status_code)

        return response_data, response.status_code

    def submit_quote(
        self,
        request: Union[QuoteRequest, dict],
        raise_on_referral: bool = False,
        raise_on_rejection: bool = False,
    ) -> QuoteResponse:
        """
        Submit a quote request (BOP or WC).

        This is the main method for submitting quotes. It handles both
        BOP and WC requests, automatically detecting the type from the
        request structure.

        Args:
            request: QuoteRequest object or raw dictionary.
            raise_on_referral: If True, raise CNAReferralError for referrals.
            raise_on_rejection: If True, raise CNARejectionError for rejections.

        Returns:
            QuoteResponse with parsed result.

        Raises:
            CNAValidationError: If the request has validation errors.
            CNAReferralError: If raise_on_referral=True and quote is referred.
            CNARejectionError: If raise_on_rejection=True and quote is rejected.
            CNAAPIError: If the API returns an unexpected error.

        Example:
            >>> response = client.submit_quote(request)
            >>> if response.is_success:
            ...     print(f"Premium: ${response.total_premium}")
        """
        # Convert QuoteRequest to dict if needed
        if isinstance(request, QuoteRequest):
            data = request.to_api_dict()
        else:
            data = request

        # Make the API call
        response_data, status_code = self._make_request(data)

        # Parse the response
        quote_response = QuoteResponse.from_api_response(response_data, status_code)

        # Log the result
        self._log_response(quote_response)

        # Handle different response types
        if quote_response.is_error:
            errors = quote_response.get_error_messages()
            raise CNAValidationError(
                message="; ".join(errors) if errors else "Quote validation failed",
                status_code=status_code,
                response_body=response_data,
            )

        if quote_response.is_referral and raise_on_referral:
            reasons = quote_response.get_referral_messages()
            raise CNAReferralError(
                message="; ".join(reasons) if reasons else "Quote referred for review",
                status_code=status_code,
                response_body=response_data,
            )

        if quote_response.is_rejection and raise_on_rejection:
            reasons = quote_response.get_rejection_messages()
            raise CNARejectionError(
                message="; ".join(reasons) if reasons else "Quote rejected",
                status_code=status_code,
                response_body=response_data,
            )

        return quote_response

    def submit_bop_quote(
        self,
        request: Union[QuoteRequest, dict],
        raise_on_referral: bool = False,
        raise_on_rejection: bool = False,
    ) -> QuoteResponse:
        """
        Submit a BOP (Business Owner Policy) quote request.

        This is a convenience method that's an alias for submit_quote().
        The request should contain BOPPolicyQuoteInqRq.

        Args:
            request: BOP quote request.
            raise_on_referral: If True, raise CNAReferralError for referrals.
            raise_on_rejection: If True, raise CNARejectionError for rejections.

        Returns:
            QuoteResponse with parsed result.
        """
        return self.submit_quote(
            request,
            raise_on_referral=raise_on_referral,
            raise_on_rejection=raise_on_rejection,
        )

    def submit_wc_quote(
        self,
        request: Union[QuoteRequest, dict],
        raise_on_referral: bool = False,
        raise_on_rejection: bool = False,
    ) -> QuoteResponse:
        """
        Submit a WC (Workers Compensation) quote request.

        This is a convenience method that's an alias for submit_quote().
        The request should contain WorkCompPolicyQuoteInqRq.

        Args:
            request: WC quote request.
            raise_on_referral: If True, raise CNAReferralError for referrals.
            raise_on_rejection: If True, raise CNARejectionError for rejections.

        Returns:
            QuoteResponse with parsed result.
        """
        return self.submit_quote(
            request,
            raise_on_referral=raise_on_referral,
            raise_on_rejection=raise_on_rejection,
        )

    def _log_response(self, response: QuoteResponse) -> None:
        """Log information about a quote response."""
        if response.is_success:
            logger.info(
                "Quote successful: quote_number=%s, premium=%s",
                response.quote_number,
                response.total_premium,
            )
        elif response.is_referral:
            logger.info(
                "Quote referred: %s",
                "; ".join(response.get_referral_messages()) or "No reason provided",
            )
        elif response.is_rejection:
            logger.info(
                "Quote rejected: %s",
                "; ".join(response.get_rejection_messages()) or "No reason provided",
            )
        else:
            logger.error(
                "Quote error: %s",
                "; ".join(response.get_error_messages()) or "Unknown error",
            )

    def close(self) -> None:
        """Close the HTTP client if we own it."""
        if self._owns_client and self._http_client is not None:
            self._http_client.close()
            self._http_client = None
