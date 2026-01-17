"""Policy issuance API client for CNA Insurance."""

from typing import Optional, Union

import httpx

from cna_client.auth import CNAAuthClient
from cna_client.config import CNAConfig
from cna_client.exceptions import CNAAPIError, CNAValidationError
from cna_client.logging import get_logger
from cna_client.models.issuance import IssuanceResponse, IssuanceStatus
from cna_client.models.quote import QuoteRequest

logger = get_logger("issuance")


class IssuanceClient:
    """
    Client for CNA Policy Issuance API.

    Handles binding/issuing policies from approved quotes.

    Example:
        >>> config = CNAConfig.from_env()
        >>> auth = CNAAuthClient(config)
        >>> issuance = IssuanceClient(config, auth)
        >>>
        >>> # Issue a policy from a successful quote
        >>> response = issuance.issue_policy(
        ...     request=quote_request,
        ...     branch_code="010",
        ...     agent_id="123456",
        ... )
        >>> if response.is_success:
        ...     print(f"Policy #{response.policy_number} issued!")
    """

    def __init__(
        self,
        config: CNAConfig,
        auth: CNAAuthClient,
        http_client: Optional[httpx.Client] = None,
    ):
        """
        Initialize the Issuance client.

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
            self._http_client = httpx.Client(timeout=90.0)  # Longer timeout for issuance
        return self._http_client

    @property
    def issue_url(self) -> str:
        """Get the policy issuance endpoint URL."""
        return f"{self.config.base_url}/policy/small-business/quotes/options/issue-policy"

    def _make_request(
        self,
        data: dict,
        branch_code: str,
        agent_id: str,
    ) -> tuple[dict, int]:
        """
        Make an authenticated POST request to the Issuance API.

        Args:
            data: Request body as dictionary.
            branch_code: Branch/producer code for the issuing agent.
            agent_id: Agent ID for the issuing agent.

        Returns:
            Tuple of (response_data, http_status_code).

        Raises:
            CNAAPIError: If the request fails at the network level.
        """
        url = self.issue_url
        headers = self.auth.get_auth_headers()

        # Add issuance-specific headers
        headers["branch-producer-cd"] = branch_code
        headers["AgentID"] = agent_id

        logger.debug("POST %s", url)
        logger.debug("Headers: branch-producer-cd=%s, AgentID=%s", branch_code, agent_id)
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
            headers["branch-producer-cd"] = branch_code
            headers["AgentID"] = agent_id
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

    def issue_policy(
        self,
        request: Union[QuoteRequest, dict],
        branch_code: str,
        agent_id: str,
    ) -> IssuanceResponse:
        """
        Issue/bind a policy from an approved quote.

        This method takes a quote request and converts it to an issuance request
        by changing the request type from *PolicyQuoteInqRq to *PolicyAddRq.

        Args:
            request: The original QuoteRequest or raw dictionary used for quoting.
            branch_code: Branch/producer code for the issuing agent.
            agent_id: Agent ID for the issuing agent.

        Returns:
            IssuanceResponse with the result.

        Raises:
            CNAValidationError: If the request has validation errors.
            CNAAPIError: If the API returns an unexpected error.

        Example:
            >>> response = client.issue_policy(
            ...     request=quote_request,
            ...     branch_code="010",
            ...     agent_id="123456",
            ... )
            >>> if response.is_success:
            ...     print(f"Policy: {response.policy_number}")
        """
        # Convert QuoteRequest to dict if needed
        if isinstance(request, QuoteRequest):
            data = request.to_api_dict()
        else:
            data = request.copy()  # Don't modify the original

        # Convert quote request to issuance request
        data = self._convert_to_issuance_request(data)

        # Make the API call
        response_data, status_code = self._make_request(data, branch_code, agent_id)

        # Parse the response
        issuance_response = IssuanceResponse.from_api_response(response_data, status_code)

        # Log the result
        self._log_response(issuance_response)

        # Raise on errors
        if issuance_response.is_error:
            errors = issuance_response.get_error_messages()
            raise CNAValidationError(
                message="; ".join(errors) if errors else "Policy issuance failed",
                status_code=status_code,
                response_body=response_data,
            )

        return issuance_response

    def issue_bop_policy(
        self,
        request: Union[QuoteRequest, dict],
        branch_code: str,
        agent_id: str,
    ) -> IssuanceResponse:
        """
        Issue a BOP (Business Owner Policy) policy.

        Convenience method for issuing BOP policies.

        Args:
            request: The original BOP quote request.
            branch_code: Branch/producer code for the issuing agent.
            agent_id: Agent ID for the issuing agent.

        Returns:
            IssuanceResponse with the result.
        """
        return self.issue_policy(request, branch_code, agent_id)

    def issue_wc_policy(
        self,
        request: Union[QuoteRequest, dict],
        branch_code: str,
        agent_id: str,
    ) -> IssuanceResponse:
        """
        Issue a WC (Workers Compensation) policy.

        Convenience method for issuing WC policies.

        Args:
            request: The original WC quote request.
            branch_code: Branch/producer code for the issuing agent.
            agent_id: Agent ID for the issuing agent.

        Returns:
            IssuanceResponse with the result.
        """
        return self.issue_policy(request, branch_code, agent_id)

    def _convert_to_issuance_request(self, data: dict) -> dict:
        """
        Convert a quote request to an issuance request.

        Changes BOPPolicyQuoteInqRq -> BOPPolicyAddRq
        Changes WorkCompPolicyQuoteInqRq -> WorkCompPolicyAddRq

        Args:
            data: Quote request dictionary.

        Returns:
            Modified dictionary for issuance.
        """
        # Find InsuranceSvcRq and convert the request type
        insurance_svc_rq = data.get("InsuranceSvcRq", [])

        for svc_rq in insurance_svc_rq:
            # Convert BOP quote request to add request
            if "BOPPolicyQuoteInqRq" in svc_rq:
                svc_rq["BOPPolicyAddRq"] = svc_rq.pop("BOPPolicyQuoteInqRq")
                logger.debug("Converted BOPPolicyQuoteInqRq to BOPPolicyAddRq")

            # Convert WC quote request to add request
            if "WorkCompPolicyQuoteInqRq" in svc_rq:
                svc_rq["WorkCompPolicyAddRq"] = svc_rq.pop("WorkCompPolicyQuoteInqRq")
                logger.debug("Converted WorkCompPolicyQuoteInqRq to WorkCompPolicyAddRq")

        return data

    def _log_response(self, response: IssuanceResponse) -> None:
        """Log information about an issuance response."""
        if response.is_success:
            logger.info(
                "Policy issued successfully: policy_number=%s, quote_number=%s, premium=%s",
                response.policy_number,
                response.quote_number,
                response.total_premium,
            )
        elif response.is_pending:
            logger.info(
                "Policy issuance pending: quote_number=%s, status=%s",
                response.quote_number,
                response.message_status_desc,
            )
        else:
            logger.error(
                "Policy issuance error: %s",
                "; ".join(response.get_error_messages()) or "Unknown error",
            )

    def close(self) -> None:
        """Close the HTTP client if we own it."""
        if self._owns_client and self._http_client is not None:
            self._http_client.close()
            self._http_client = None
