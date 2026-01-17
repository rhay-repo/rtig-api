#!/usr/bin/env python3
"""
Example: Submitting a WC (Workers Compensation) quote to the CNA API.

This demonstrates the complete flow from building a WC quote request
to submitting it and handling the response.

Usage:
    1. Copy .env.example to .env and fill in your credentials
    2. Run: python examples/submit_wc_quote.py

Note: This example will make a real API call to CNA's pre-production environment.
"""

import sys
from datetime import date, timedelta
from pathlib import Path

# Add src to path for development
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from cna_client import (
    CNAClient,
    WCQuoteRequestBuilder,
    CNAReferralError,
    CNARejectionError,
    CNAValidationError,
)
from cna_client.logging import setup_logging


def build_sample_wc_request():
    """Build a sample WC quote request."""
    effective_date = date.today() + timedelta(days=7)
    expiration_date = effective_date + timedelta(days=365)

    request = (
        WCQuoteRequestBuilder()
        # Client identification
        .set_client_info(
            login_id="QATEST",
            org="API",
            app_name="Full Quote",
        )
        # Producer/agent info
        .set_producer(branch_code="010", contract_number="000000")
        # Business information
        .set_business_info(
            name="Acme Landscaping Services",
            fein="987654321",
            sic_code="07821_51",  # Lawn and garden services
            legal_entity="LL",  # LLC
            full_time_employees=8,
            part_time_employees=4,
            name_info_id="N001",
        )
        # Mailing address
        .set_mailing_address(
            street="456 Garden Way",
            city="San Luis Obispo",
            state="CA",
            postal_code="93401",
            phone="805-555-9876",
        )
        # Policy term
        .set_policy_term(effective_date, expiration_date)
        .set_years_in_business(15)
        # Add work location
        .add_location(
            location_id="L1",
            street="456 Garden Way",
            city="San Luis Obispo",
            state="CA",
            postal_code="93401",
        )
        # Add WC classifications with payroll
        .add_classification(
            state="CA",
            class_code="0042",  # Landscape gardening
            payroll=350000,
            location_ref="L1",
        )
        .add_classification(
            state="CA",
            class_code="8810A",  # Clerical office employees
            payroll=75000,
            location_ref="L1",
        )
        # Estimated premium
        .set_estimated_annual_premium(45000)
        # Underwriting questions
        .add_question_answer("WORK21352", "NO")
        .add_question_answer("WORK21353", "NO")
        .add_question_answer("WORK21354", "NO")
        .add_question_answer("WORK21369", "NO")
        .add_question_answer("WORK21515", "NO")
        .add_question_answer("WORK21516", "NO")
        .add_question_answer("WORK21532", "NO")
        .add_question_answer("UWSTMT", "YES")
        .build()
    )

    return request


def main():
    setup_logging(level="INFO")

    print("=" * 60)
    print("WC QUOTE SUBMISSION EXAMPLE")
    print("=" * 60)
    print()

    # Build the quote request
    print("Building WC quote request...")
    request = build_sample_wc_request()
    print("  Request built successfully")
    print()

    # Submit using the unified client
    with CNAClient.from_env() as client:
        print(f"Connected to: {client.config.base_url}")
        print()

        print("Submitting WC quote...")
        try:
            response = client.quotes.submit_wc_quote(request)

            # Handle different response types
            if response.is_success:
                print()
                print("SUCCESS!")
                print("-" * 40)
                print(f"  Quote Number:    {response.quote_number}")
                print(f"  Policy Number:   {response.policy_number}")
                if response.total_premium:
                    print(f"  Total Premium:   ${response.total_premium:,.2f}")
                print(f"  Effective Date:  {response.effective_date}")
                print(f"  Expiration Date: {response.expiration_date}")

            elif response.is_referral:
                print()
                print("REFERRAL - Quote requires underwriting review")
                print("-" * 40)
                print(f"  Quote Number: {response.quote_number}")
                print()
                print("  Referral Reasons:")
                for reason in response.referral_reasons:
                    print(f"    - [{reason.code}] {reason.description}")

            elif response.is_rejection:
                print()
                print("REJECTION - Quote was declined")
                print("-" * 40)
                print("  Rejection Reasons:")
                for reason in response.rejection_reasons:
                    print(f"    - [{reason.code}] {reason.description}")

        except CNAValidationError as e:
            print()
            print(f"VALIDATION ERROR: {e}")
            print("-" * 40)
            print("  Please check the request data and try again.")

        except CNAReferralError as e:
            print()
            print(f"REFERRAL ERROR: {e}")

        except CNARejectionError as e:
            print()
            print(f"REJECTION ERROR: {e}")

    print()
    print("Done!")


if __name__ == "__main__":
    main()
