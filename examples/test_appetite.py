#!/usr/bin/env python3
"""
Example: Test Appetite API against CNA.

This script demonstrates how to use the Appetite API to:
1. Search for business classifications
2. Get details for a specific SIC code
3. Retrieve underwriting questions and statements

Usage:
    1. Copy .env.example to .env and fill in your credentials
    2. Run: python examples/test_appetite.py
"""

import sys
from pathlib import Path

# Add src to path for development
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from cna_client.config import CNAConfig
from cna_client.auth import CNAAuthClient
from cna_client.appetite import AppetiteClient
from cna_client.logging import setup_logging


def main():
    # Set up logging
    setup_logging(level="INFO")

    try:
        # Load configuration from environment
        config = CNAConfig.from_env()
        print(f"Environment: {config.environment.value}")
        print(f"Base URL: {config.base_url}")
        print()

        # Create clients
        auth = CNAAuthClient(config)
        appetite = AppetiteClient(config, auth)

        # Example 1: Search for classifications
        print("=" * 60)
        print("SEARCHING FOR 'PET' CLASSIFICATIONS")
        print("=" * 60)

        results = appetite.search_classifications("pet", state="IL")
        print(f"Found {len(results.classifications)} classifications:\n")

        for i, c in enumerate(results.classifications[:5], 1):  # Show first 5
            print(f"{i}. {c.sic_code}: {c.description}")
            print(f"   NAICS: {c.naicsCd} - {c.naicsDesc}")
            print(f"   BOP Available: {c.has_bop_appetite}")
            print(f"   WC Available: {c.has_wc_appetite}")
            print()

        if not results.classifications:
            print("No classifications found. Try a different search term.")
            return

        # Example 2: Get details for a specific SIC
        sic_code = results.classifications[0].sic_code
        print("=" * 60)
        print(f"GETTING DETAILS FOR SIC: {sic_code}")
        print("=" * 60)

        classification = appetite.get_classification(
            sic_code,
            state="IL",
            include_uw_questions=True,
        )
        print(f"SIC: {classification.sic_code}")
        print(f"Description: {classification.description}")
        print(f"GL Class: {classification.glClassCd} - {classification.glClassDesc}")
        print(f"Premium Basis: {classification.premiumBasisCd}")
        print()

        # Example 3: Get underwriting questions
        print("=" * 60)
        print(f"UNDERWRITING QUESTIONS FOR SIC: {sic_code}")
        print("=" * 60)

        questions = appetite.get_underwriting_questions(sic_code, state="IL")
        print(f"Found {len(questions)} questions:\n")

        for i, q in enumerate(questions[:10], 1):  # Show first 10
            print(f"{i}. [{q.question_code}]")
            print(f"   {q.question_text}")
            if q.excluded_states:
                print(f"   (Excluded in: {', '.join(q.excluded_states)})")
            print()

        # Example 4: Get underwriting statements
        print("=" * 60)
        print(f"UNDERWRITING STATEMENTS FOR SIC: {sic_code}")
        print("=" * 60)

        statements = appetite.get_underwriting_statements(sic_code)
        print(f"Found {len(statements)} statements:\n")

        for i, s in enumerate(statements[:5], 1):  # Show first 5
            print(f"{i}. [{s.statement_code}]")
            text = s.statement_text or ""
            # Truncate long statements
            if len(text) > 100:
                text = text[:100] + "..."
            print(f"   {text}")
            print()

        # Cleanup
        appetite.close()
        auth.close()

        print("=" * 60)
        print("APPETITE API TEST COMPLETE")
        print("=" * 60)

    except ValueError as e:
        print(f"Configuration error: {e}")
        print("Make sure you have a .env file with CNA_USERNAME and CNA_PASSWORD")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
