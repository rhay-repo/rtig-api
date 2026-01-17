#!/usr/bin/env python3
"""
Example: Building a WC (Workers Compensation) quote request.

This script demonstrates how to use the WCQuoteRequestBuilder
to construct a complete WC quote request matching the CNA API format.

Usage:
    python examples/build_wc_request.py
"""

import json
import sys
from datetime import date, timedelta
from pathlib import Path

# Add src to path for development
sys.path.insert(0, str(Path(__file__).parent.parent / "src"))

from cna_client.builders import WCQuoteRequestBuilder


def main():
    # Calculate policy dates (1 year from today)
    effective_date = date.today()
    expiration_date = effective_date + timedelta(days=365)

    # Build the request using the fluent builder API
    builder = WCQuoteRequestBuilder()

    request = (
        builder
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
        # Underwriting questions (common WC questions)
        .add_question_answer("WORK21352", "NO")
        .add_question_answer("WORK21353", "NO")
        .add_question_answer("WORK21354", "NO")
        .add_question_answer("WORK21369", "NO")
        .add_question_answer("WORK21515", "NO")
        .add_question_answer("WORK21516", "NO")
        .add_question_answer("WORK21532", "NO")
        .add_question_answer("UWSTMT", "YES")  # Acknowledge UW statements
        .build()
    )

    # Convert to API-ready dictionary
    api_data = request.to_api_dict()

    # Pretty print the JSON
    print("=" * 60)
    print("WORKERS COMPENSATION QUOTE REQUEST")
    print("=" * 60)
    print(json.dumps(api_data, indent=2))
    print()

    # Show some key values
    print("=" * 60)
    print("KEY VALUES")
    print("=" * 60)
    wc_rq = api_data["InsuranceSvcRq"][0]["WorkCompPolicyQuoteInqRq"][0]
    name_info = wc_rq["InsuredOrPrincipal"][0]["GeneralPartyInfo"]["NameInfo"][0]
    print(f"Business Name: {name_info['CommlName']['CommercialName']['value']}")
    print(f"Name Info ID: {name_info['id']}")
    print(f"SIC Code: {wc_rq['InsuredOrPrincipal'][0]['InsuredOrPrincipalInfo']['BusinessInfo']['SICCd']['value']}")
    print(f"Effective Date: {wc_rq['CommlPolicy']['ContractTerm']['EffectiveDt']['value']}")

    wc_line = wc_rq["WorkCompLineBusiness"]
    print(f"Estimated Premium: ${wc_line['CurrentTermAmt']['Amt']['value']:,}")

    rate_state = wc_line["WorkCompRateState"][0]
    print(f"Rate State: {rate_state['StateProvCd']['value']}")
    print(f"Classifications: {len(rate_state['WorkCompLocInfo'][0]['WorkCompRateClass'])}")
    print()

    # Save to file for reference
    output_file = Path(__file__).parent / "sample_wc_request.json"
    with open(output_file, "w") as f:
        json.dump(api_data, f, indent=2)
    print(f"Saved to: {output_file}")


if __name__ == "__main__":
    main()
