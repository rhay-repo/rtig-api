#!/usr/bin/env python3
"""
Example: Test authentication against CNA API.

This script demonstrates how to authenticate with the CNA API
and obtain an access token.

Usage:
    1. Copy .env.example to .env and fill in your credentials
    2. Run: python examples/test_auth.py
"""

import sys
from pathlib import Path

# Add src to path for development
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from cna_client.config import CNAConfig
from cna_client.auth import CNAAuthClient
from cna_client.logging import setup_logging


def main():
    # Set up logging to see what's happening
    setup_logging(level="DEBUG")

    try:
        # Load configuration from environment
        config = CNAConfig.from_env()
        print(f"Environment: {config.environment.value}")
        print(f"Token URL: {config.token_url}")
        print()

        # Create auth client and get token
        with CNAAuthClient(config) as auth:
            print("Fetching access token...")
            print(f"Endpoint: {config.token_url}")
            print(f"Timeout: Connect=10s, Read=120s, Write=30s")
            print()
            
            try:
                token = auth.get_token()

                print("✓ Success! Token obtained.")
                print(f"Token (first 50 chars): {token[:50]}...")
                print()

                # Get full auth headers
                headers = auth.get_auth_headers()
                print("Auth headers for API requests:")
                for key, value in headers.items():
                    if key == "Authorization":
                        print(f"  {key}: Bearer {value[7:57]}...")
                    else:
                        print(f"  {key}: {value}")
            except Exception as e:
                print(f"\n✗ Error occurred: {type(e).__name__}")
                print(f"  {str(e)}")
                print("\nCheck the logs above for detailed request/response information.")
                print("\nTo test credentials manually with curl, try:")
                print(f"  curl -X POST {config.token_url} \\")
                print(f"    -u '<username>:<password>' \\")
                print(f"    -H 'Content-Type: application/x-www-form-urlencoded' \\")
                print(f"    -d 'grant_type=client_credentials'")
                print("\nOr without grant_type:")
                print(f"  curl -X POST {config.token_url} \\")
                print(f"    -u '<username>:<password>'")
                print(f"\n(Replace <username> and <password> with your actual credentials)")
                raise

    except ValueError as e:
        print(f"Configuration error: {e}")
        print("Make sure you have a .env file with CNA_USERNAME and CNA_PASSWORD")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
