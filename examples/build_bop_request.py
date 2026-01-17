#!/usr/bin/env python3
"""
Example: Building a BOP (Business Owner Policy) quote request.

This script demonstrates how to use the BOPQuoteRequestBuilder
to construct a complete BOP quote request matching the CNA API format.

Usage:
    python examples/build_bop_request.py
"""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

# Add src to path for development
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from cna_client.builders import BOPQuoteRequestBuilder


def main():
    # Calculate policy dates (1 year from today)
    effective_date = date.today()
    expiration_date = effective_date + timedelta(days=365)

    # Build the request using the fluent builder API
    builder = BOPQuoteRequestBuilder()

    request = (
        builder
        # Client identification
        .set_client_info(
            login_id="SAMPLE",
            org="CNA",
            app_name="QuoteApp",
            version="1.0",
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
            # Building details
            construction_code="JM",  # Joisted Masonry
            year_built=2015,
            square_feet=3500,
            num_stories=1,
            num_basements=0,
            # Improvement years
            heating_year=2020,
            plumbing_year=2015,
            roofing_year=2020,
            wiring_year=2015,
            # Protection
            distance_to_fire_station_miles=2,
            distance_to_hydrant_feet=500,
            # Property coverages
            total_insured_value=750000,
            bpp_limit=150000,  # Business Personal Property
            building_limit=500000,
            building_deductible=1000,
            wind_hail_deductible=0,
            # Liability classification
            gl_class_code="56319E",
            gl_class_desc="Retail Stores - Pet",
            gl_exposure=500000,  # Gross sales
            gl_premium_basis="GrSales",
        )
        # Liability limits
        .set_liability_limits(
            general_aggregate=2000000,
            per_occurrence=1000000,
        )
        # Underwriting questions
        .add_question_answer("UWSTMT", "YES")  # Acknowledge UW statements
        .build()
    )

    # Convert to API-ready dictionary
    api_data = request.to_api_dict()

    # Pretty print the JSON
    print("=" * 60)
    print("BOP QUOTE REQUEST")
    print("=" * 60)
    print(json.dumps(api_data, indent=2))
    print()

    # Show some key values
    print("=" * 60)
    print("KEY VALUES")
    print("=" * 60)
    bop_rq = api_data["InsuranceSvcRq"][0]["BOPPolicyQuoteInqRq"][0]
    print(f"Business Name: {bop_rq['InsuredOrPrincipal'][0]['GeneralPartyInfo']['NameInfo'][0]['CommlName']['CommercialName']['value']}")
    print(f"SIC Code: {bop_rq['InsuredOrPrincipal'][0]['InsuredOrPrincipalInfo']['BusinessInfo']['SICCd']['value']}")
    print(f"Effective Date: {bop_rq['CommlPolicy']['ContractTerm']['EffectiveDt']['value']}")
    print(f"Location: {bop_rq['Location'][0]['Addr']['City']['value']}, {bop_rq['Location'][0]['Addr']['StateProvCd']['value']}")
    print()

    # Save to file for reference
    output_file = Path(__file__).parent / "sample_bop_request.json"
    with open(output_file, "w") as f:
        json.dump(api_data, f, indent=2)
    print(f"Saved to: {output_file}")


if __name__ == "__main__":
    main()
