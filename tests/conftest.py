"""Pytest configuration and shared fixtures."""

import pytest
import httpx
import respx

from cna_client.config import CNAConfig, Environment


@pytest.fixture
def test_config() -> CNAConfig:
    """Create a test configuration."""
    return CNAConfig(
        username="test_user",
        password="test_password",
        environment=Environment.PRE_PRODUCTION,
        branch_producer_cd="010000000",
        agent_id="test110",
    )


@pytest.fixture
def mock_token_response() -> dict:
    """Sample successful token response."""
    return {
        "token_type": "Bearer",
        "access_token": "eyJraWQiOiI0ZE96bEdPbGkwSEV4b0FsMEVhUU1WM2ZTb0dUd3NQbm1WQ1lRbTVnRkhNIiwiYWxnIjoiUlMyNTYifQ.eyJ2ZXIiOjEsImp0aSI6IkFULkFTQW1Ddkc4SWpTY1NlbVFGUXZQcXdLaGdKel9GeEozWVlIMDFsNFJjd1UifQ.signature",
        "expires_in": 28800,
        "scope": "openid",
    }


@pytest.fixture
def http_client():
    """Create a test HTTP client."""
    with httpx.Client() as client:
        yield client
