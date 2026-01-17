"""Configuration management for CNA API client."""

import os
from dataclasses import dataclass
from enum import Enum
from typing import Optional

from dotenv import load_dotenv


class Environment(Enum):
    """CNA API environments."""

    PRE_PRODUCTION = "pre-production"
    PRODUCTION = "production"


@dataclass
class CNAConfig:
    """Configuration for CNA API client."""

    username: str
    password: str
    environment: Environment = Environment.PRE_PRODUCTION
    branch_producer_cd: str = "010000000"
    agent_id: str = "test110"

    @property
    def base_url(self) -> str:
        """Get the base URL for the configured environment."""
        if self.environment == Environment.PRODUCTION:
            return "https://apis.cna.com"
        return "https://drt-apis.cna.com"

    @property
    def token_url(self) -> str:
        """Get the token endpoint URL."""
        return f"{self.base_url}/security/external-token/small-business"

    @classmethod
    def from_env(cls, environment: Optional[str] = None) -> "CNAConfig":
        """
        Load configuration from environment variables.

        Environment variables:
            CNA_USERNAME: API username
            CNA_PASSWORD: API password
            CNA_ENVIRONMENT: 'pre-production' or 'production'
            CNA_BRANCH_PRODUCER_CD: Branch and producer code
            CNA_AGENT_ID: Agent identifier
        """
        load_dotenv()

        username = os.getenv("CNA_USERNAME", "").strip()
        password = os.getenv("CNA_PASSWORD", "").strip()

        if not username or not password:
            raise ValueError(
                "CNA_USERNAME and CNA_PASSWORD environment variables are required"
            )

        env_str = environment or os.getenv("CNA_ENVIRONMENT", "pre-production")
        try:
            env = Environment(env_str.lower())
        except ValueError:
            raise ValueError(
                f"Invalid environment: {env_str}. "
                f"Must be 'pre-production' or 'production'"
            )

        return cls(
            username=username,
            password=password,
            environment=env,
            branch_producer_cd=os.getenv("CNA_BRANCH_PRODUCER_CD", "010000000"),
            agent_id=os.getenv("CNA_AGENT_ID", "test110"),
        )
