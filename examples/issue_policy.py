#!/usr/bin/env python3
"""
Example: Issuing a policy from a successful quote.

This demonstrates the complete flow from building a quote request,
submitting it, and then issuing/binding the policy.

Usage:
    1. Copy .env.example to .env and fill in your credentials
    2. Run: python examples/issue_policy.py

Note: This example will make real API calls to CNA's pre-production environment.
"""

import sys
from datetime import date, timedelta
from pathlib import Path

# Add src to path for development
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from cna_client import (
    CNAClient,
    BOPQuoteRequestBuilder,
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
    print("POLICY ISSUANCE EXAMPLE")
    print("=" * 60)
    print()

    # Build the quote request
    print("Step 1: Building quote request...")
    request = build_sample_request()
    print("  Request built successfully")
    print()

    # Define agent information for issuance
    branch_code = "010"
    agent_id = "000000"

    with CNAClient.from_env() as client:
        print(f"Connected to: {client.config.base_url}")
        print()

        # Step 2: Submit the quote first
        print("Step 2: Submitting quote...")
        try:
            quote_response = client.quotes.submit_quote(request)

            if quote_response.is_success:
                print("  Quote successful!")
                print(f"    Quote Number:  {quote_response.quote_number}")
                print(f"    Premium:       ${quote_response.total_premium:,.2f}" if quote_response.total_premium else "    Premium:       N/A")
                print()

            elif quote_response.is_referral:
                print("  Quote referred for underwriting review.")
                print("  Cannot proceed with issuance until referral is resolved.")
                for reason in quote_response.referral_reasons:
                    print(f"    - {reason.description}")
                return

            elif quote_response.is_rejection:
                print("  Quote rejected.")
                print("  Cannot proceed with issuance.")
                for reason in quote_response.rejection_reasons:
                    print(f"    - {reason.description}")
                return

        except CNAValidationError as e:
            print(f"  Quote validation error: {e}")
            return

        # Step 3: Issue the policy
        print("Step 3: Issuing policy...")
        print(f"  Using branch_code={branch_code}, agent_id={agent_id}")
        print()

        try:
            issuance_response = client.issuance.issue_policy(
                request=request,
                branch_code=branch_code,
                agent_id=agent_id,
            )

            if issuance_response.is_success:
                print("=" * 60)
                print("POLICY ISSUED SUCCESSFULLY!")
                print("=" * 60)
                print()
                print(f"  Policy Number:   {issuance_response.policy_number}")
                print(f"  Quote Number:    {issuance_response.quote_number}")
                print(f"  Total Premium:   ${issuance_response.total_premium:,.2f}" if issuance_response.total_premium else "  Total Premium:   N/A")
                print(f"  Effective Date:  {issuance_response.effective_date}")
                print(f"  Expiration Date: {issuance_response.expiration_date}")
                print(f"  Policy Status:   {issuance_response.policy_status}")

            elif issuance_response.is_pending:
                print()
                print("POLICY ISSUANCE PENDING")
                print("-" * 40)
                print(f"  Quote Number: {issuance_response.quote_number}")
                print(f"  Status: {issuance_response.message_status_desc}")
                print()
                print("  The policy is being processed. Check back later for the")
                print("  final policy number.")

        except CNAValidationError as e:
            print()
            print(f"ISSUANCE ERROR: {e}")
            print("-" * 40)
            print("  Error Messages:")
            for msg in str(e).split("; "):
                print(f"    - {msg}")

    print()
    print("Done!")


def demo_direct_issuance():
    """
    Alternative demo showing direct issuance without checking quote first.

    WARNING: In production, you should always verify the quote is successful
    and not referred before attempting issuance.
    """
    request = build_sample_request()

    with CNAClient.from_env() as client:
        try:
            # Issue directly (assumes you already know the quote is good)
            response = client.issuance.issue_bop_policy(
                request=request,
                branch_code="010",
                agent_id="000000",
            )

            if response.is_success:
                print(f"Policy #{response.policy_number} issued!")
                print(f"Premium: ${response.total_premium:,.2f}")

        except CNAValidationError as e:
            print(f"Issuance failed: {e}")


if __name__ == "__main__":
    main()
