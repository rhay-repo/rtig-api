"""Tests for configuration module."""

import os
import pytest

from cna_client.config import CNAConfig, Environment


class TestCNAConfig:
    """Tests for CNAConfig class."""

    def test_pre_production_base_url(self):
        """Pre-production config should use drt-apis URL."""
        config = CNAConfig(
            username="user",
            password="pass",
            environment=Environment.PRE_PRODUCTION,
        )
        assert config.base_url == "https://drt-apis.cna.com"

    def test_production_base_url(self):
        """Production config should use apis URL."""
        config = CNAConfig(
            username="user",
            password="pass",
            environment=Environment.PRODUCTION,
        )
        assert config.base_url == "https://apis.cna.com"

    def test_token_url(self):
        """Token URL should be constructed from base URL."""
        config = CNAConfig(
            username="user",
            password="pass",
            environment=Environment.PRE_PRODUCTION,
        )
        assert config.token_url == "https://drt-apis.cna.com/security/external-token/small-business"

    def test_default_values(self):
        """Default values should be set correctly."""
        config = CNAConfig(username="user", password="pass")
        assert config.environment == Environment.PRE_PRODUCTION
        assert config.branch_producer_cd == "010000000"
        assert config.agent_id == "test110"

    def test_from_env(self, monkeypatch):
        """Should load configuration from environment variables."""
        monkeypatch.setenv("CNA_USERNAME", "env_user")
        monkeypatch.setenv("CNA_PASSWORD", "env_pass")
        monkeypatch.setenv("CNA_ENVIRONMENT", "production")
        monkeypatch.setenv("CNA_BRANCH_PRODUCER_CD", "020000000")
        monkeypatch.setenv("CNA_AGENT_ID", "agent123")

        config = CNAConfig.from_env()

        assert config.username == "env_user"
        assert config.password == "env_pass"
        assert config.environment == Environment.PRODUCTION
        assert config.branch_producer_cd == "020000000"
        assert config.agent_id == "agent123"

    def test_from_env_missing_credentials(self, monkeypatch):
        """Should raise error if credentials are missing."""
        monkeypatch.delenv("CNA_USERNAME", raising=False)
        monkeypatch.delenv("CNA_PASSWORD", raising=False)

        with pytest.raises(ValueError, match="CNA_USERNAME and CNA_PASSWORD"):
            CNAConfig.from_env()

    def test_from_env_invalid_environment(self, monkeypatch):
        """Should raise error for invalid environment value."""
        monkeypatch.setenv("CNA_USERNAME", "user")
        monkeypatch.setenv("CNA_PASSWORD", "pass")
        monkeypatch.setenv("CNA_ENVIRONMENT", "invalid")

        with pytest.raises(ValueError, match="Invalid environment"):
            CNAConfig.from_env()
