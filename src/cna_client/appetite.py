"""Appetite API client for CNA Insurance."""

from typing import Optional

import httpx

from cna_client.auth import CNAAuthClient
from cna_client.config import CNAConfig
from cna_client.exceptions import CNAAPIError
from cna_client.logging import get_logger
from cna_client.models.appetite import (
    Classification,
    ClassificationSearchResult,
    UnderwritingQuestion,
    UnderwritingStatement,
)

logger = get_logger("appetite")


class AppetiteClient:
    """
    Client for CNA Appetite & Eligibility API.

    The Appetite API is used to check business eligibility before quoting,
    retrieve SIC classifications, and get required underwriting questions.

    Example:
        >>> config = CNAConfig.from_env()
        >>> auth = CNAAuthClient(config)
        >>> appetite = AppetiteClient(config, auth)
        >>>
        >>> # Search for classifications
        >>> results = appetite.search_classifications("pet store", state="IL")
        >>> for c in results.classifications:
        ...     print(f"{c.sic_code}: {c.description}")
        >>>
        >>> # Get underwriting questions for a specific SIC
        >>> questions = appetite.get_underwriting_questions("56990_53", state="IL")
    """

    def __init__(
        self,
        config: CNAConfig,
        auth: CNAAuthClient,
        http_client: Optional[httpx.Client] = None,
    ):
        """
        Initialize the Appetite client.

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
            self._http_client = httpx.Client(timeout=30.0)
        return self._http_client

    @property
    def base_url(self) -> str:
        """Get the base URL for appetite endpoints."""
        return f"{self.config.base_url}/underwriting/small-business/appetite"

    def _make_request(
        self,
        endpoint: str,
        params: Optional[dict] = None,
    ) -> dict | list:
        """
        Make an authenticated GET request to the Appetite API.

        Args:
            endpoint: API endpoint path (appended to base_url).
            params: Optional query parameters.

        Returns:
            Parsed JSON response.

        Raises:
            CNAAPIError: If the request fails.
        """
        url = f"{self.base_url}{endpoint}"
        headers = self.auth.get_auth_headers()

        # Remove None values from params
        if params:
            params = {k: v for k, v in params.items() if v is not None}

        logger.debug("GET %s params=%s", url, params)

        try:
            response = self.http_client.get(url, headers=headers, params=params)
        except httpx.RequestError as e:
            logger.error("Network error: %s", e)
            raise CNAAPIError(f"Network error: {e}")

        if response.status_code == 401:
            # Token might be expired, try refreshing
            logger.info("Got 401, refreshing token and retrying...")
            headers = self.auth.get_auth_headers(force_refresh=True)
            response = self.http_client.get(url, headers=headers, params=params)

        if response.status_code != 200:
            logger.error(
                "API error %d: %s",
                response.status_code,
                response.text[:500],
            )
            raise CNAAPIError(
                f"Appetite API error: {response.status_code}",
                status_code=response.status_code,
                response_body=response.json() if response.text else None,
            )

        return response.json()

    def get_classifications(
        self,
        state: Optional[str] = None,
        restrict_to_quote_advantage: Optional[bool] = None,
    ) -> ClassificationSearchResult:
        """
        Get all available business classifications.

        Note: This endpoint returns a large payload. Consider using
        search_classifications() for more targeted queries.

        Args:
            state: Filter by state abbreviation (e.g., "IL").
            restrict_to_quote_advantage: If True, only return QuoteAdvantage eligible.

        Returns:
            ClassificationSearchResult containing list of classifications.
        """
        params = {
            "stAbbrn": state,
            "restrictAppetiteToQuoteAdvantage": (
                str(restrict_to_quote_advantage).lower()
                if restrict_to_quote_advantage is not None
                else None
            ),
        }

        data = self._make_request("/classifications", params)
        return ClassificationSearchResult.from_api_response(data)

    def get_classification(
        self,
        sic: str,
        state: Optional[str] = None,
        include_uw_questions: bool = False,
        include_uw_info: bool = False,
        restrict_to_quote_advantage: Optional[bool] = None,
    ) -> Classification:
        """
        Get details for a specific SIC classification.

        Args:
            sic: SIC code (e.g., "56990_53").
            state: Filter by state abbreviation.
            include_uw_questions: Include underwriting questions in response.
            include_uw_info: Include underwriting info flag.
            restrict_to_quote_advantage: Filter by QuoteAdvantage eligibility.

        Returns:
            Classification details.
        """
        params = {
            "stAbbrn": state,
            "includeUWQuestions": str(include_uw_questions).lower(),
            "uwInfoFlag": str(include_uw_info).lower(),
            "restrictAppetiteToQuoteAdvantage": (
                str(restrict_to_quote_advantage).lower()
                if restrict_to_quote_advantage is not None
                else None
            ),
        }

        data = self._make_request(f"/classifications/{sic}", params)

        # API may return list or single object
        if isinstance(data, list):
            if not data:
                raise CNAAPIError(f"No classification found for SIC: {sic}")
            return Classification(**data[0])

        return Classification(**data)

    def search_classifications(
        self,
        query: str,
        state: Optional[str] = None,
        search_by: str = "sic",
        include_uw_questions: bool = False,
        include_uw_info: bool = False,
        restrict_to_quote_advantage: Optional[bool] = None,
    ) -> ClassificationSearchResult:
        """
        Search for business classifications by SIC code or description.

        Args:
            query: Search term (SIC code, NAICS code, or description).
            state: Filter by state abbreviation (e.g., "IL").
            search_by: Search field - "sic" or "naicsCd".
            include_uw_questions: Include underwriting questions in response.
            include_uw_info: Include underwriting info flag.
            restrict_to_quote_advantage: Filter by QuoteAdvantage eligibility.

        Returns:
            ClassificationSearchResult with matching classifications.

        Example:
            >>> results = appetite.search_classifications("pet", state="IL")
            >>> for c in results.classifications:
            ...     print(f"{c.sic_code}: {c.description}")
        """
        params = {
            search_by: query,
            "stAbbrn": state,
            "includeUWQuestions": str(include_uw_questions).lower(),
            "uwInfoFlag": str(include_uw_info).lower(),
            "restrictAppetiteToQuoteAdvantage": (
                str(restrict_to_quote_advantage).lower()
                if restrict_to_quote_advantage is not None
                else None
            ),
        }

        data = self._make_request("/classifications/search", params)
        return ClassificationSearchResult.from_api_response(data)

    def get_underwriting_questions(
        self,
        sic: str,
        state: Optional[str] = None,
        is_quote_advantage_channel: bool = False,
        only_refer_questions: bool = False,
    ) -> list[UnderwritingQuestion]:
        """
        Get underwriting questions for a specific SIC classification.

        These questions must be answered when submitting a quote.
        The response includes information about which answers lead
        to acceptance, referral, or rejection.

        Args:
            sic: SIC code (e.g., "56990_53").
            state: State abbreviation to filter state-specific questions.
            is_quote_advantage_channel: Filter for QuoteAdvantage channel.
            only_refer_questions: Only return questions that can cause referral.

        Returns:
            List of UnderwritingQuestion objects.

        Example:
            >>> questions = appetite.get_underwriting_questions("56990_53", state="IL")
            >>> for q in questions:
            ...     print(f"{q.question_code}: {q.question_text}")
        """
        params = {
            "stAbbrn": state,
            "isQuoteAdvantageChannel": str(is_quote_advantage_channel).lower(),
            "onlyReferQuestions": str(only_refer_questions).lower(),
        }

        data = self._make_request(f"/{sic}/underwriting-questions", params)

        # Response structure may vary
        if isinstance(data, dict):
            questions_data = data.get("com.cna_UnderwritingQuestion", [])
        elif isinstance(data, list):
            questions_data = data
        else:
            questions_data = []

        return [UnderwritingQuestion(**q) for q in questions_data]

    def get_underwriting_statements(
        self,
        sic: str,
    ) -> list[UnderwritingStatement]:
        """
        Get underwriting statements for a specific SIC classification.

        Statements are attestations that must be acknowledged when
        submitting a quote (typically answered "YES" to confirm).

        Args:
            sic: SIC code (e.g., "56990_53").

        Returns:
            List of UnderwritingStatement objects.

        Example:
            >>> statements = appetite.get_underwriting_statements("56990_53")
            >>> for s in statements:
            ...     print(f"{s.statement_code}: {s.statement_text}")
        """
        data = self._make_request(f"/{sic}/underwriting-statements")

        # Response structure may vary
        if isinstance(data, dict):
            statements_data = data.get("com.cna_UnderwritingStatement", [])
        elif isinstance(data, list):
            statements_data = data
        else:
            statements_data = []

        return [UnderwritingStatement(**s) for s in statements_data]

    def close(self) -> None:
        """Close the HTTP client if we own it."""
        if self._owns_client and self._http_client is not None:
            self._http_client.close()
            self._http_client = None
