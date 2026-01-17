#!/usr/bin/env python3
"""
Example: Submitting a BOP quote to the CNA API.

This demonstrates the complete flow from building a quote request
to submitting it and handling the response.

Usage:
    1. Copy .env.example to .env and fill in your credentials
    2. Run: python examples/submit_bop_quote.py

Note: This example will make a real API call to CNA's pre-production environment.
"""

import sys
from datetime import date, timedelta
from pathlib import Path

# Add src to path for development
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from cna_client import (
    CNAClient,
    BOPQuoteRequestBuilder,
    CNAReferralError,
    CNARejectionError,
    CNAValidationError,
)
from cna_client.logging import setup_logging


def build_sample_request():
    """Build a sample BOP quote request."""
    effective_date = date.today() + timedelta(days=7)  # Start a week from now
    expiration_date = effective_date + timedelta(days=365)

    request = (
        BOPQuoteRequestBuilder()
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
            name="Pet Supply Emporium",
            fein="123456789",
            sic_code="56990_53",  # Pet stores
            legal_entity="CP",  # Corporation
            full_time_employees=3,
            part_time_employees=2,
        )
        # Mailing address
        .set_mailing_address(
            street="123 Commerce Street",
            city="Chicago",
            state="IL",
            postal_code="60601",
            phone="312-555-1234",
        )
        # Policy term
        .set_policy_term(effective_date, expiration_date)
        .set_controlling_state("IL")
        # Loss history
        .set_loss_history(num_losses=0, prior_insurer="StateFarm")
        .set_years_in_business(5)
        # Add location with building details
        .add_location(
            location_id="L1",
            street="123 Commerce Street",
            city="Chicago",
            state="IL",
            postal_code="60601",
            construction_code="JM",  # Joisted Masonry
            year_built=2015,
            square_feet=3500,
            num_stories=1,
            num_basements=0,
            heating_year=2020,
            plumbing_year=2015,
            roofing_year=2020,
            wiring_year=2015,
            distance_to_fire_station_miles=2,
            distance_to_hydrant_feet=500,
            total_insured_value=750000,
            bpp_limit=150000,
            building_limit=500000,
            building_deductible=1000,
            gl_class_code="56319E",
            gl_class_desc="Retail Stores - Pet",
            gl_exposure=500000,
            gl_premium_basis="GrSales",
        )
        # Liability limits
        .set_liability_limits(
            general_aggregate=2000000,
            per_occurrence=1000000,
        )
        # Underwriting questions
        .add_question_answer("UWSTMT", "YES")
        .build()
    )

    return request


def main():
    setup_logging(level="INFO")

    print("=" * 60)
    print("BOP QUOTE SUBMISSION EXAMPLE")
    print("=" * 60)
    print()

    # Build the quote request
    print("Building quote request...")
    request = build_sample_request()
    print("  Request built successfully")
    print()

    # Submit using the unified client
    with CNAClient.from_env() as client:
        print(f"Connected to: {client.config.base_url}")
        print()

        print("Submitting quote...")
        try:
            # Submit the quote - by default doesn't raise on referral/rejection
            response = client.quotes.submit_quote(request)

            # Handle different response types
            if response.is_success:
                print()
                print("SUCCESS!")
                print("-" * 40)
                print(f"  Quote Number:    {response.quote_number}")
                print(f"  Policy Number:   {response.policy_number}")
                print(f"  Total Premium:   ${response.total_premium:,.2f}" if response.total_premium else "  Total Premium:   N/A")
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
            # Only raised if raise_on_referral=True
            print()
            print(f"REFERRAL ERROR: {e}")

        except CNARejectionError as e:
            # Only raised if raise_on_rejection=True
            print()
            print(f"REJECTION ERROR: {e}")

    print()
    print("Done!")


def demo_with_exception_handling():
    """
    Alternative demo showing how to use raise_on_referral and raise_on_rejection.

    This approach is useful when you want to use try/except for flow control.
    """
    request = build_sample_request()

    with CNAClient.from_env() as client:
        try:
            # This will raise exceptions on referral or rejection
            response = client.quotes.submit_quote(
                request,
                raise_on_referral=True,
                raise_on_rejection=True,
            )
            # If we get here, it was successful
            print(f"Success! Quote #{response.quote_number}")

        except CNAValidationError as e:
            print(f"Validation failed: {e}")
            # Fix the request data and retry

        except CNAReferralError as e:
            print(f"Quote referred: {e}")
            # Quote may proceed after underwriter review

        except CNARejectionError as e:
            print(f"Quote rejected: {e}")
            # Business does not meet underwriting guidelines


if __name__ == "__main__":
    main()
