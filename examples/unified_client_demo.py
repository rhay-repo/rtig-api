#!/usr/bin/env python3
"""
Example: Using the unified CNAClient.

This demonstrates the recommended way to use the CNA API client
with the unified CNAClient facade.

Usage:
    1. Copy .env.example to .env and fill in your credentials
    2. Run: python examples/unified_client_demo.py
"""

import sys
from pathlib import Path

# Add src to path for development
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from cna_client import CNAClient
from cna_client.logging import setup_logging


def main():
    setup_logging(level="INFO")

    # Use context manager for automatic cleanup
    with CNAClient.from_env() as client:
        print(f"Connected to: {client.config.base_url}")
        print()

        # Search for business classifications
        print("Searching for 'clothing' classifications...")
        results = client.appetite.search_classifications(
            "clothing",
            state="IN",
            include_uw_questions=False,
        )

        print(f"Found {len(results.classifications)} matches:\n")
        for c in results.classifications[:5]:
            print(f"  {c.sic_code}: {c.description}")
            print(f"    BOP: {'Yes' if c.has_bop_appetite else 'No'} | "
                  f"WC: {'Yes' if c.has_wc_appetite else 'No'}")
        print()

        # Get underwriting questions for first result
        if results.classifications:
            sic = results.classifications[0].sic_code
            print(f"Getting underwriting questions for {sic}...")

            questions = client.appetite.get_underwriting_questions(sic, state="IN")
            print(f"Found {len(questions)} questions")

            if questions:
                print("\nFirst 3 questions:")
                for q in questions[:3]:
                    print(f"  [{q.question_code}] {q.question_text}")

    print("\nDone!")


if __name__ == "__main__":
    main()
