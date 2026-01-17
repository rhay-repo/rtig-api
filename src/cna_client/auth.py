"""Authentication client for CNA API."""

import base64
import time
from dataclasses import dataclass
from typing import Optional

import httpx

from cna_client.config import CNAConfig
from cna_client.exceptions import CNAAuthenticationError
from cna_client.logging import get_logger

logger = get_logger("auth")


@dataclass
class TokenInfo:
    """Container for OAuth token information."""

    access_token: str
    token_type: str
    expires_in: int
    scope: str
    acquired_at: float  # Unix timestamp when token was acquired

    @property
    def expires_at(self) -> float:
        """Unix timestamp when the token expires."""
        return self.acquired_at + self.expires_in

    def is_expired(self, buffer_seconds: int = 300) -> bool:
        """
        Check if the token is expired or about to expire.

        Args:
            buffer_seconds: Consider token expired this many seconds before
                           actual expiration (default 5 minutes).

        Returns:
            True if token is expired or will expire within buffer period.
        """
        return time.time() >= (self.expires_at - buffer_seconds)


class CNAAuthClient:
    """
    Authentication client for CNA Insurance APIs.

    Handles OAuth token acquisition, caching, and automatic refresh.

    Example:
        >>> config = CNAConfig.from_env()
        >>> auth = CNAAuthClient(config)
        >>> token = auth.get_token()
        >>> headers = auth.get_auth_headers()
    """

    def __init__(
        self,
        config: CNAConfig,
        http_client: Optional[httpx.Client] = None,
    ):
        """
        Initialize the authentication client.

        Args:
            config: CNA API configuration with credentials.
            http_client: Optional httpx client for making requests.
                        If not provided, a new client will be created.
        """
        self.config = config
        self._http_client = http_client
        self._owns_client = http_client is None
        self._token: Optional[TokenInfo] = None

    @property
    def http_client(self) -> httpx.Client:
        """Get or create the HTTP client."""
        if self._http_client is None:
            # Use more granular timeout: 10s connect, 120s read, 30s write, 10s pool
            timeout = httpx.Timeout(10.0, read=120.0, write=30.0, pool=10.0)
            self._http_client = httpx.Client(timeout=timeout)
        return self._http_client

    def _get_basic_auth_header(self) -> str:
        """Generate Basic Auth header value from credentials."""
        credentials = f"{self.config.username}:{self.config.password}"
        encoded = base64.b64encode(credentials.encode()).decode()
        logger.debug("Basic Auth - Username length: %d, Password length: %d", 
                     len(self.config.username), len(self.config.password))
        logger.debug("Basic Auth - Encoded (first 20 chars): %s...", encoded[:20])
        return f"Basic {encoded}"

    def _fetch_token(self) -> TokenInfo:
        """
        Fetch a new access token from the OKTA endpoint.

        Returns:
            TokenInfo containing the access token and metadata.

        Raises:
            CNAAuthenticationError: If authentication fails.
        """
        logger.info("Fetching new access token from %s", self.config.token_url)
        logger.debug("Request URL: %s", self.config.token_url)
        logger.debug("Request method: POST")

        headers = {
            "Authorization": self._get_basic_auth_header(),
            "Content-Type": "application/x-www-form-urlencoded",
        }
        # Log headers but mask the auth token
        safe_headers = {k: "***REDACTED***" if k == "Authorization" else v for k, v in headers.items()}
        logger.debug("Request headers: %s", safe_headers)

        # Try with grant_type as OAuth2 standard, even though docs don't explicitly mention it
        form_data = {"grant_type": "client_credentials"}
        logger.debug("Request form data: %s", form_data)

        start_time = time.time()
        try:
            logger.debug("Sending POST request with grant_type=client_credentials...")
            response = self.http_client.post(
                self.config.token_url,
                headers=headers,
                data=form_data,  # Send as form-urlencoded data
            )
            elapsed = time.time() - start_time
            logger.info("Received response in %.2f seconds", elapsed)
        except httpx.TimeoutException as e:
            elapsed = time.time() - start_time
            logger.error("Request timed out after %.2f seconds: %s", elapsed, e)
            logger.error("Timeout details: %s", str(e))
            raise CNAAuthenticationError(f"Request timed out after {elapsed:.2f} seconds: {e}")
        except httpx.ConnectError as e:
            elapsed = time.time() - start_time
            logger.error("Connection error after %.2f seconds: %s", elapsed, e)
            logger.error("Connection error details: %s", str(e))
            raise CNAAuthenticationError(f"Failed to connect to token endpoint: {e}")
        except httpx.RequestError as e:
            elapsed = time.time() - start_time
            logger.error("Network error after %.2f seconds: %s", elapsed, e)
            logger.error("Error type: %s", type(e).__name__)
            logger.error("Error details: %s", str(e))
            raise CNAAuthenticationError(f"Failed to connect to token endpoint: {e}")

        # Log response details
        logger.info("Response status: %d %s", response.status_code, response.reason_phrase)
        logger.debug("Response headers: %s", dict(response.headers))
        logger.debug("Response content length: %d bytes", len(response.content))
        
        # Log response body preview (first 500 chars) for debugging
        response_preview = response.text[:500] if response.text else "(empty)"
        logger.debug("Response body preview: %s", response_preview)

        if response.status_code == 401:
            logger.error("Authentication failed: Invalid credentials")
            logger.error("Full response: %s", response.text)
            raise CNAAuthenticationError(
                "Authentication failed: Invalid username or password"
            )

        if response.status_code != 200:
            logger.error(
                "Token request failed with status %d: %s",
                response.status_code,
                response.text,
            )
            raise CNAAuthenticationError(
                f"Token request failed with status {response.status_code}: {response.text}"
            )

        try:
            data = response.json()
            logger.debug("Parsed JSON response keys: %s", list(data.keys()))
        except ValueError as e:
            logger.error("Failed to parse token response: %s", e)
            logger.error("Response text: %s", response.text)
            raise CNAAuthenticationError(f"Invalid token response format: {e}")

        token = TokenInfo(
            access_token=data["access_token"],
            token_type=data.get("token_type", "Bearer"),
            expires_in=data.get("expires_in", 28800),  # Default 8 hours
            scope=data.get("scope", "openid"),
            acquired_at=time.time(),
        )

        logger.info(
            "Successfully acquired token (expires in %d seconds)",
            token.expires_in,
        )

        return token

    def get_token(self, force_refresh: bool = False) -> str:
        """
        Get a valid access token, refreshing if necessary.

        Args:
            force_refresh: If True, fetch a new token even if current is valid.

        Returns:
            The access token string.

        Raises:
            CNAAuthenticationError: If token acquisition fails.
        """
        if force_refresh or self._token is None or self._token.is_expired():
            if self._token is not None and self._token.is_expired():
                logger.info("Token expired, refreshing...")
            self._token = self._fetch_token()

        return self._token.access_token

    def get_auth_headers(self, force_refresh: bool = False) -> dict[str, str]:
        """
        Get headers required for authenticated API requests.

        Args:
            force_refresh: If True, fetch a new token even if current is valid.

        Returns:
            Dictionary of headers including Authorization and other required headers.
        """
        token = self.get_token(force_refresh=force_refresh)

        return {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "branch-producer-cd": self.config.branch_producer_cd,
            "AgentID": self.config.agent_id,
        }

    def clear_token(self) -> None:
        """Clear the cached token, forcing a refresh on next request."""
        self._token = None
        logger.debug("Token cache cleared")

    def close(self) -> None:
        """Close the HTTP client if we own it."""
        if self._owns_client and self._http_client is not None:
            self._http_client.close()
            self._http_client = None

    def __enter__(self) -> "CNAAuthClient":
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        """Context manager exit - close the client."""
        self.close()
