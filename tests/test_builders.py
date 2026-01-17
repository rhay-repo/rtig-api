"""Tests for quote request builders."""

import json
from datetime import date
from pathlib import Path

import pytest

from cna_client.builders.bop import BOPQuoteRequestBuilder
from cna_client.builders.wc import WCQuoteRequestBuilder


class TestBOPQuoteRequestBuilder:
    """Tests for BOP quote request builder."""

    def test_build_minimal_request(self):
        """Should build a valid minimal BOP request."""
        builder = BOPQuoteRequestBuilder()
        request = (
            builder
            .set_business_info(
                name="Test Business",
                fein="123456789",
                sic_code="56990_53",
                full_time_employees=2,
            )
            .set_mailing_address("123 Main St", "Chicago", "IL", "60601")
            .set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
            .add_location(
                location_id="L1",
                street="123 Main St",
                city="Chicago",
                state="IL",
                postal_code="60601",
            )
            .add_question_answer("UWSTMT", "YES")
            .build()
        )

        # Verify structure
        assert request.signon_rq is not None
        assert request.insurance_svc_rq is not None
        assert len(request.insurance_svc_rq) == 1
        assert request.insurance_svc_rq[0].bop_policy_quote_inq_rq is not None

    def test_build_request_matches_sample_structure(self):
        """Should produce JSON matching the expected CNA structure."""
        builder = BOPQuoteRequestBuilder()
        request = (
            builder
            .set_client_info("SAMPLE", "CNA", "SAMPLE", "1")
            .set_producer("010", "000000")
            .set_business_info(
                name="BOP Sample Request",
                fein="921231231",
                sic_code="56990_53",
                legal_entity="CP",
                full_time_employees=1,
                part_time_employees=2,
            )
            .set_mailing_address(
                "872 Jadewood Drive", "GARY", "IN", "46408",
                phone="111-111-1111"
            )
            .set_policy_term(date(2026, 1, 13), date(2027, 1, 13))
            .set_controlling_state("IN")
            .set_loss_history(num_losses=0, prior_insurer="Unknown")
            .set_years_in_business(10)
            .add_location(
                location_id="L1",
                street="872 Jadewood Drive",
                city="GARY",
                state="IN",
                postal_code="46408",
                construction_code="JM",
                year_built=2010,
                square_feet=10000,
                num_stories=1,
                num_basements=1,
                heating_year=2021,
                plumbing_year=2021,
                roofing_year=2010,
                wiring_year=2010,
                distance_to_fire_station_miles=4,
                distance_to_hydrant_feet=1000,
                total_insured_value=1000000,
                bpp_limit=20000,
                building_limit=10000,
                building_deductible=1000,
                wind_hail_deductible=0,
                gl_class_code="56319E",
                gl_class_desc="Clothing Stores - Athletic",
                gl_exposure=1000000,
            )
            .set_liability_limits(general_aggregate=2000000, per_occurrence=1000000)
            .add_question_answer("UWSTMT", "YES")
            .build()
        )

        # Convert to dict and verify key structures
        data = request.to_api_dict()

        # Verify SignonRq
        assert data["SignonRq"]["SignonPswd"]["CustId"]["CustLoginId"] == "SAMPLE"
        assert data["SignonRq"]["ClientApp"]["Org"] == "CNA"

        # Verify InsuranceSvcRq structure
        bop_rq = data["InsuranceSvcRq"][0]["BOPPolicyQuoteInqRq"][0]

        # Verify Producer
        assert bop_rq["Producer"][0]["ProducerInfo"]["ContractNumber"]["value"] == "000000"
        assert bop_rq["Producer"][0]["ProducerInfo"]["com.cna_branchCode"][0]["value"] == "010"

        # Verify InsuredOrPrincipal
        insured = bop_rq["InsuredOrPrincipal"][0]
        assert insured["GeneralPartyInfo"]["NameInfo"][0]["CommlName"]["CommercialName"]["value"] == "BOP Sample Request"

        # Verify Policy
        assert bop_rq["CommlPolicy"]["LOBCd"]["value"] == "BOP"
        assert bop_rq["CommlPolicy"]["ControllingStateProvCd"]["value"] == "IN"

        # Verify Location
        assert bop_rq["Location"][0]["id"] == "L1"

        # Verify BOPLineBusiness
        assert bop_rq["BOPLineBusiness"]["LOBCd"]["value"] == "BOP"

        # Verify Question Answer
        qa = bop_rq["BOPLineBusiness"]["com.cna_QuestionAnswer"][0]
        assert qa["com.cna_QuestionCd"]["value"] == "UWSTMT"
        assert qa["YesNoCd"]["value"] == "YES"

    def test_missing_business_name_raises_error(self):
        """Should raise ValueError if business name is missing."""
        builder = BOPQuoteRequestBuilder()
        builder.set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
        builder.add_location("L1", "123 Main", "City", "IL", "60601")

        with pytest.raises(ValueError, match="Business name is required"):
            builder.build()

    def test_missing_location_raises_error(self):
        """Should raise ValueError if no location is added."""
        builder = BOPQuoteRequestBuilder()
        builder.set_business_info("Test", "123456789", "56990_53")
        builder.set_policy_term(date(2024, 1, 1), date(2025, 1, 1))

        with pytest.raises(ValueError, match="At least one location is required"):
            builder.build()

    def test_missing_dates_raises_error(self):
        """Should raise ValueError if policy dates are missing."""
        builder = BOPQuoteRequestBuilder()
        builder.set_business_info("Test", "123456789", "56990_53")
        builder.add_location("L1", "123 Main", "City", "IL", "60601")

        with pytest.raises(ValueError, match="effective and expiration dates"):
            builder.build()

    def test_multiple_locations(self):
        """Should handle multiple locations correctly."""
        builder = BOPQuoteRequestBuilder()
        request = (
            builder
            .set_business_info("Test", "123456789", "56990_53")
            .set_mailing_address("123 Main", "City", "IL", "60601")
            .set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
            .add_location("L1", "123 Main", "City1", "IL", "60601")
            .add_location("L2", "456 Oak", "City2", "IL", "60602")
            .build()
        )

        data = request.to_api_dict()
        bop_rq = data["InsuranceSvcRq"][0]["BOPPolicyQuoteInqRq"][0]

        assert len(bop_rq["Location"]) == 2
        assert bop_rq["Location"][0]["id"] == "L1"
        assert bop_rq["Location"][1]["id"] == "L2"


class TestWCQuoteRequestBuilder:
    """Tests for WC quote request builder."""

    def test_build_minimal_request(self):
        """Should build a valid minimal WC request."""
        builder = WCQuoteRequestBuilder()
        request = (
            builder
            .set_business_info(
                name="Test Business",
                fein="123456789",
                sic_code="07821_51",
                full_time_employees=2,
            )
            .set_mailing_address("123 Main St", "Los Angeles", "CA", "90001")
            .set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
            .add_location("L1", "123 Main St", "Los Angeles", "CA", "90001")
            .add_classification("CA", "8810A", payroll=50000, location_ref="L1")
            .add_question_answer("UWSTMT", "YES")
            .build()
        )

        # Verify structure
        assert request.signon_rq is not None
        assert request.insurance_svc_rq is not None
        assert len(request.insurance_svc_rq) == 1
        assert request.insurance_svc_rq[0].work_comp_policy_quote_inq_rq is not None

    def test_build_request_matches_sample_structure(self):
        """Should produce JSON matching the expected CNA structure."""
        builder = WCQuoteRequestBuilder()
        request = (
            builder
            .set_client_info("QATEST", "API", "Full Quote")
            .set_producer("010", "000000")
            .set_business_info(
                name="Workers Compensation Sample Request",
                fein="921231231",
                sic_code="07821_51",
                legal_entity="LL",
                full_time_employees=2,
                part_time_employees=0,
                name_info_id="N001",
            )
            .set_mailing_address(
                "1030 Southwood Dr", "San Luis Obispo", "CA", "93401",
                phone="111-111-1111"
            )
            .set_policy_term(date(2026, 1, 13), date(2027, 1, 13))
            .set_years_in_business(12)
            .add_location("L1", "1030 Southwood Dr", "San Luis Obispo", "CA", "93401")
            .add_classification("CA", "8810A", payroll=0, location_ref="L1")
            .set_estimated_annual_premium(20000)
            .add_question_answer("WORK21352", "NO")
            .add_question_answer("WORK21353", "NO")
            .add_question_answer("UWSTMT", "YES")
            .build()
        )

        # Convert to dict and verify key structures
        data = request.to_api_dict()

        # Verify SignonRq
        assert data["SignonRq"]["SignonPswd"]["CustId"]["CustLoginId"] == "QATEST"
        assert data["SignonRq"]["ClientApp"]["Org"] == "API"

        # Verify InsuranceSvcRq structure
        wc_rq = data["InsuranceSvcRq"][0]["WorkCompPolicyQuoteInqRq"][0]

        # Verify Producer
        assert wc_rq["Producer"][0]["ProducerInfo"]["ContractNumber"]["value"] == "000000"

        # Verify InsuredOrPrincipal
        insured = wc_rq["InsuredOrPrincipal"][0]
        name_info = insured["GeneralPartyInfo"]["NameInfo"][0]
        assert name_info["CommlName"]["CommercialName"]["value"] == "Workers Compensation Sample Request"
        assert name_info["id"] == "N001"

        # Verify Location
        assert wc_rq["Location"][0]["id"] == "L1"

        # Verify WorkCompLineBusiness
        wc_line = wc_rq["WorkCompLineBusiness"]
        assert wc_line["CurrentTermAmt"]["Amt"]["value"] == 20000

        # Verify Rate State
        rate_state = wc_line["WorkCompRateState"][0]
        assert rate_state["StateProvCd"]["value"] == "CA"
        assert rate_state["WorkCompLocInfo"][0]["LocationRef"] == "L1"
        assert rate_state["WorkCompLocInfo"][0]["NameInfoRef"] == "N001"

        # Verify Question Answers
        qa_list = wc_line["com.cna_QuestionAnswer"]
        assert len(qa_list) == 3
        assert qa_list[0]["com.cna_QuestionCd"]["value"] == "WORK21352"

    def test_missing_business_name_raises_error(self):
        """Should raise ValueError if business name is missing."""
        builder = WCQuoteRequestBuilder()
        builder.set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
        builder.add_location("L1", "123 Main", "City", "CA", "90001")

        with pytest.raises(ValueError, match="Business name is required"):
            builder.build()

    def test_multiple_classifications_same_state(self):
        """Should handle multiple classifications in same state."""
        builder = WCQuoteRequestBuilder()
        request = (
            builder
            .set_business_info("Test", "123456789", "07821_51")
            .set_mailing_address("123 Main", "City", "CA", "90001")
            .set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
            .add_location("L1", "123 Main", "City", "CA", "90001")
            .add_classification("CA", "8810A", payroll=50000, location_ref="L1")
            .add_classification("CA", "8742", payroll=75000, location_ref="L1")
            .build()
        )

        data = request.to_api_dict()
        wc_rq = data["InsuranceSvcRq"][0]["WorkCompPolicyQuoteInqRq"][0]
        wc_line = wc_rq["WorkCompLineBusiness"]

        # Should have one rate state with multiple rate classes
        assert len(wc_line["WorkCompRateState"]) == 1
        rate_classes = wc_line["WorkCompRateState"][0]["WorkCompLocInfo"][0]["WorkCompRateClass"]
        assert len(rate_classes) == 2


class TestBuilderIntegration:
    """Integration tests comparing builder output to sample files."""

    @pytest.fixture
    def reference_dir(self):
        """Get reference material directory."""
        return Path(__file__).parent.parent / "referenceMaterial"

    def test_bop_builder_produces_valid_json(self):
        """BOP builder should produce valid JSON that can be serialized."""
        builder = BOPQuoteRequestBuilder()
        request = (
            builder
            .set_business_info("Test", "123456789", "56990_53")
            .set_mailing_address("123 Main", "City", "IL", "60601")
            .set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
            .add_location("L1", "123 Main", "City", "IL", "60601")
            .build()
        )

        # Should serialize to JSON without errors
        json_str = json.dumps(request.to_api_dict(), indent=2)
        assert json_str is not None
        assert len(json_str) > 100

        # Should parse back to dict
        parsed = json.loads(json_str)
        assert "SignonRq" in parsed
        assert "InsuranceSvcRq" in parsed

    def test_wc_builder_produces_valid_json(self):
        """WC builder should produce valid JSON that can be serialized."""
        builder = WCQuoteRequestBuilder()
        request = (
            builder
            .set_business_info("Test", "123456789", "07821_51")
            .set_mailing_address("123 Main", "City", "CA", "90001")
            .set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
            .add_location("L1", "123 Main", "City", "CA", "90001")
            .add_classification("CA", "8810A", location_ref="L1")
            .build()
        )

        # Should serialize to JSON without errors
        json_str = json.dumps(request.to_api_dict(), indent=2)
        assert json_str is not None
        assert len(json_str) > 100

        # Should parse back to dict
        parsed = json.loads(json_str)
        assert "SignonRq" in parsed
        assert "InsuranceSvcRq" in parsed
