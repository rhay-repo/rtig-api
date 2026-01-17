"""Tests for authentication module."""

import time
import pytest
import httpx
import respx

from cna_client.auth import CNAAuthClient, TokenInfo
from cna_client.config import CNAConfig, Environment
from cna_client.exceptions import CNAAuthenticationError


class TestTokenInfo:
    """Tests for TokenInfo class."""

    def test_expires_at(self):
        """Should calculate expiration timestamp correctly."""
        token = TokenInfo(
            access_token="test",
            token_type="Bearer",
            expires_in=3600,
            scope="openid",
            acquired_at=1000.0,
        )
        assert token.expires_at == 4600.0

    def test_is_expired_fresh_token(self):
        """Fresh token should not be expired."""
        token = TokenInfo(
            access_token="test",
            token_type="Bearer",
            expires_in=3600,
            scope="openid",
            acquired_at=time.time(),
        )
        assert not token.is_expired()

    def test_is_expired_old_token(self):
        """Old token should be expired."""
        token = TokenInfo(
            access_token="test",
            token_type="Bearer",
            expires_in=3600,
            scope="openid",
            acquired_at=time.time() - 4000,  # Acquired 4000 seconds ago
        )
        assert token.is_expired()

    def test_is_expired_with_buffer(self):
        """Token should be considered expired within buffer period."""
        token = TokenInfo(
            access_token="test",
            token_type="Bearer",
            expires_in=3600,
            scope="openid",
            acquired_at=time.time() - 3400,  # 200 seconds until expiry
        )
        # With default 300 second buffer, should be expired
        assert token.is_expired(buffer_seconds=300)
        # With smaller buffer, should not be expired
        assert not token.is_expired(buffer_seconds=100)


class TestCNAAuthClient:
    """Tests for CNAAuthClient class."""

    @respx.mock
    def test_successful_token_fetch(self, test_config, mock_token_response):
        """Should successfully fetch and parse token."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )

        with CNAAuthClient(test_config) as auth:
            token = auth.get_token()

        assert token == mock_token_response["access_token"]

    @respx.mock
    def test_token_caching(self, test_config, mock_token_response):
        """Should cache token and not refetch on subsequent calls."""
        route = respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )

        with CNAAuthClient(test_config) as auth:
            token1 = auth.get_token()
            token2 = auth.get_token()

        assert token1 == token2
        assert route.call_count == 1

    @respx.mock
    def test_force_refresh(self, test_config, mock_token_response):
        """Should refetch token when force_refresh is True."""
        route = respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )

        with CNAAuthClient(test_config) as auth:
            auth.get_token()
            auth.get_token(force_refresh=True)

        assert route.call_count == 2

    @respx.mock
    def test_invalid_credentials(self, test_config):
        """Should raise CNAAuthenticationError on 401 response."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(401, text="Unauthorized")
        )

        with CNAAuthClient(test_config) as auth:
            with pytest.raises(CNAAuthenticationError, match="Invalid username or password"):
                auth.get_token()

    @respx.mock
    def test_server_error(self, test_config):
        """Should raise CNAAuthenticationError on server error."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(500, text="Internal Server Error")
        )

        with CNAAuthClient(test_config) as auth:
            with pytest.raises(CNAAuthenticationError, match="status 500"):
                auth.get_token()

    @respx.mock
    def test_network_error(self, test_config):
        """Should raise CNAAuthenticationError on network error."""
        respx.post(test_config.token_url).mock(side_effect=httpx.ConnectError("Connection failed"))

        with CNAAuthClient(test_config) as auth:
            with pytest.raises(CNAAuthenticationError, match="Failed to connect"):
                auth.get_token()

    @respx.mock
    def test_get_auth_headers(self, test_config, mock_token_response):
        """Should return properly formatted auth headers."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )

        with CNAAuthClient(test_config) as auth:
            headers = auth.get_auth_headers()

        assert headers["Authorization"] == f"Bearer {mock_token_response['access_token']}"
        assert headers["Content-Type"] == "application/json"
        assert headers["branch-producer-cd"] == test_config.branch_producer_cd
        assert headers["AgentID"] == test_config.agent_id

    @respx.mock
    def test_clear_token(self, test_config, mock_token_response):
        """Should clear cached token."""
        route = respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )

        with CNAAuthClient(test_config) as auth:
            auth.get_token()
            auth.clear_token()
            auth.get_token()

        assert route.call_count == 2

    @respx.mock
    def test_automatic_refresh_on_expiry(self, test_config, mock_token_response):
        """Should automatically refresh expired token."""
        route = respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )

        with CNAAuthClient(test_config) as auth:
            # Get initial token
            auth.get_token()

            # Manually expire the token
            auth._token.acquired_at = time.time() - 30000

            # Should trigger refresh
            auth.get_token()

        assert route.call_count == 2
