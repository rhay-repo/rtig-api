"""Tests for Policy Issuance API client."""

from datetime import date

import pytest
import httpx
import respx

from cna_client.auth import CNAAuthClient
from cna_client.builders import BOPQuoteRequestBuilder, WCQuoteRequestBuilder
from cna_client.config import CNAConfig, Environment
from cna_client.exceptions import CNAValidationError
from cna_client.issuance import IssuanceClient
from cna_client.models.issuance import IssuanceResponse, IssuanceStatus


@pytest.fixture
def sample_bop_request():
    """Create a sample BOP request."""
    return (
        BOPQuoteRequestBuilder()
        .set_client_info("TEST", "CNA", "Test App")
        .set_producer("010", "000000")
        .set_business_info("Test Business", "123456789", "56990_53")
        .set_mailing_address("123 Main St", "Chicago", "IL", "60601")
        .set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
        .add_location("L1", "123 Main St", "Chicago", "IL", "60601")
        .add_question_answer("UWSTMT", "YES")
        .build()
    )


@pytest.fixture
def sample_wc_request():
    """Create a sample WC request."""
    return (
        WCQuoteRequestBuilder()
        .set_client_info("TEST", "CNA", "Test App")
        .set_producer("010", "000000")
        .set_business_info("Test Business", "123456789", "07821_51")
        .set_mailing_address("123 Main St", "Los Angeles", "CA", "90001")
        .set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
        .add_location("L1", "123 Main St", "Los Angeles", "CA", "90001")
        .add_classification("CA", "8810A", payroll=50000, location_ref="L1")
        .add_question_answer("UWSTMT", "YES")
        .build()
    )


@pytest.fixture
def mock_bop_issuance_success():
    """Sample successful BOP issuance response."""
    return {
        "InsuranceSvcRs": [{
            "BOPPolicyAddRs": [{
                "MsgStatus": {
                    "MsgStatusCd": {"value": "Success"},
                    "MsgStatusDesc": {"value": "Policy issued successfully"}
                },
                "CommlPolicy": {
                    "PolicyNumber": {"value": "BOP-2024-001234"},
                    "QuoteNumber": {"value": "Q123456789"},
                    "PolicyStatusCd": {"value": "Issued"},
                    "ContractTerm": {
                        "EffectiveDt": {"value": "2024-01-01"},
                        "ExpirationDt": {"value": "2025-01-01"}
                    },
                    "TotalPremiumAmt": {
                        "Amt": {"value": 2500.00},
                        "CurrencyCd": {"value": "USD"}
                    }
                }
            }]
        }]
    }


@pytest.fixture
def mock_wc_issuance_success():
    """Sample successful WC issuance response."""
    return {
        "InsuranceSvcRs": [{
            "WorkCompPolicyAddRs": [{
                "MsgStatus": {
                    "MsgStatusCd": {"value": "Success"},
                    "MsgStatusDesc": {"value": "Policy issued successfully"}
                },
                "CommlPolicy": {
                    "PolicyNumber": {"value": "WC-2024-005678"},
                    "QuoteNumber": {"value": "Q987654321"},
                    "PolicyStatusCd": {"value": "Issued"},
                    "ContractTerm": {
                        "EffectiveDt": {"value": "2024-01-01"},
                        "ExpirationDt": {"value": "2025-01-01"}
                    },
                    "TotalPremiumAmt": {
                        "Amt": {"value": 15000.00},
                        "CurrencyCd": {"value": "USD"}
                    }
                }
            }]
        }]
    }


@pytest.fixture
def mock_issuance_pending():
    """Sample pending issuance response."""
    return {
        "InsuranceSvcRs": [{
            "BOPPolicyAddRs": [{
                "MsgStatus": {
                    "MsgStatusCd": {"value": "Pending"},
                    "MsgStatusDesc": {"value": "Policy issuance in progress"}
                },
                "CommlPolicy": {
                    "QuoteNumber": {"value": "Q123456789"}
                }
            }]
        }]
    }


@pytest.fixture
def mock_issuance_error():
    """Sample issuance error response."""
    return {
        "errors": [
            {
                "field": "CommlPolicy.QuoteNumber",
                "message": "Quote not found or expired",
                "code": "ISS001"
            },
            {
                "field": "InsuredOrPrincipal",
                "message": "Insured information is incomplete",
                "code": "ISS002"
            }
        ]
    }


class TestIssuanceResponse:
    """Tests for IssuanceResponse parsing."""

    def test_parse_bop_success_response(self, mock_bop_issuance_success):
        """Should parse a successful BOP issuance response."""
        response = IssuanceResponse.from_api_response(mock_bop_issuance_success)

        assert response.is_success
        assert response.policy_number == "BOP-2024-001234"
        assert response.quote_number == "Q123456789"
        assert response.total_premium == 2500.00
        assert response.effective_date == "2024-01-01"
        assert response.expiration_date == "2025-01-01"
        assert response.policy_status == "Issued"

    def test_parse_wc_success_response(self, mock_wc_issuance_success):
        """Should parse a successful WC issuance response."""
        response = IssuanceResponse.from_api_response(mock_wc_issuance_success)

        assert response.is_success
        assert response.policy_number == "WC-2024-005678"
        assert response.quote_number == "Q987654321"
        assert response.total_premium == 15000.00

    def test_parse_pending_response(self, mock_issuance_pending):
        """Should parse a pending issuance response."""
        response = IssuanceResponse.from_api_response(mock_issuance_pending)

        assert response.is_pending
        assert response.quote_number == "Q123456789"
        assert response.message_status_desc == "Policy issuance in progress"

    def test_parse_error_response(self, mock_issuance_error):
        """Should parse an error response."""
        response = IssuanceResponse.from_api_response(mock_issuance_error, http_status=400)

        assert response.is_error
        assert len(response.validation_errors) == 2
        messages = response.get_error_messages()
        assert any("Quote not found" in m for m in messages)

    def test_status_properties(self):
        """Should provide correct status properties."""
        success = IssuanceResponse(status=IssuanceStatus.SUCCESS)
        assert success.is_success
        assert not success.is_pending
        assert not success.is_error

        pending = IssuanceResponse(status=IssuanceStatus.PENDING)
        assert not pending.is_success
        assert pending.is_pending
        assert not pending.is_error

        error = IssuanceResponse(status=IssuanceStatus.ERROR)
        assert not error.is_success
        assert not error.is_pending
        assert error.is_error

    def test_get_error_messages(self):
        """Should combine error messages from multiple sources."""
        response = IssuanceResponse(
            status=IssuanceStatus.ERROR,
            error_message="General error occurred",
        )
        messages = response.get_error_messages()
        assert "General error occurred" in messages


class TestIssuanceClient:
    """Tests for IssuanceClient class."""

    @respx.mock
    def test_issue_bop_policy_success(
        self, test_config, mock_token_response, sample_bop_request, mock_bop_issuance_success
    ):
        """Should issue a BOP policy and return success response."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        issue_url = f"{test_config.base_url}/policy/small-business/quotes/options/issue-policy"
        respx.post(issue_url).mock(
            return_value=httpx.Response(200, json=mock_bop_issuance_success)
        )

        auth = CNAAuthClient(test_config)
        client = IssuanceClient(test_config, auth)

        response = client.issue_policy(
            sample_bop_request,
            branch_code="010",
            agent_id="123456",
        )

        assert response.is_success
        assert response.policy_number == "BOP-2024-001234"
        assert response.total_premium == 2500.00

        client.close()
        auth.close()

    @respx.mock
    def test_issue_wc_policy_success(
        self, test_config, mock_token_response, sample_wc_request, mock_wc_issuance_success
    ):
        """Should issue a WC policy and return success response."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        issue_url = f"{test_config.base_url}/policy/small-business/quotes/options/issue-policy"
        respx.post(issue_url).mock(
            return_value=httpx.Response(200, json=mock_wc_issuance_success)
        )

        auth = CNAAuthClient(test_config)
        client = IssuanceClient(test_config, auth)

        response = client.issue_policy(
            sample_wc_request,
            branch_code="010",
            agent_id="654321",
        )

        assert response.is_success
        assert response.policy_number == "WC-2024-005678"
        assert response.total_premium == 15000.00

        client.close()
        auth.close()

    @respx.mock
    def test_issue_policy_includes_required_headers(
        self, test_config, mock_token_response, sample_bop_request, mock_bop_issuance_success
    ):
        """Should include branch-producer-cd and AgentID headers."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        issue_url = f"{test_config.base_url}/policy/small-business/quotes/options/issue-policy"
        issue_route = respx.post(issue_url).mock(
            return_value=httpx.Response(200, json=mock_bop_issuance_success)
        )

        auth = CNAAuthClient(test_config)
        client = IssuanceClient(test_config, auth)

        client.issue_policy(
            sample_bop_request,
            branch_code="010",
            agent_id="ABC123",
        )

        # Verify the headers were sent
        request = issue_route.calls.last.request
        assert request.headers["branch-producer-cd"] == "010"
        assert request.headers["AgentID"] == "ABC123"

        client.close()
        auth.close()

    @respx.mock
    def test_issue_policy_converts_request_type(
        self, test_config, mock_token_response, sample_bop_request, mock_bop_issuance_success
    ):
        """Should convert BOPPolicyQuoteInqRq to BOPPolicyAddRq."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        issue_url = f"{test_config.base_url}/policy/small-business/quotes/options/issue-policy"
        issue_route = respx.post(issue_url).mock(
            return_value=httpx.Response(200, json=mock_bop_issuance_success)
        )

        auth = CNAAuthClient(test_config)
        client = IssuanceClient(test_config, auth)

        client.issue_policy(
            sample_bop_request,
            branch_code="010",
            agent_id="123456",
        )

        # Verify the request body was converted
        import json
        request = issue_route.calls.last.request
        body = json.loads(request.content)

        # Should have BOPPolicyAddRq, not BOPPolicyQuoteInqRq
        insurance_svc_rq = body["InsuranceSvcRq"][0]
        assert "BOPPolicyAddRq" in insurance_svc_rq
        assert "BOPPolicyQuoteInqRq" not in insurance_svc_rq

        client.close()
        auth.close()

    @respx.mock
    def test_issue_policy_validation_error(
        self, test_config, mock_token_response, sample_bop_request, mock_issuance_error
    ):
        """Should raise CNAValidationError for validation errors."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        issue_url = f"{test_config.base_url}/policy/small-business/quotes/options/issue-policy"
        respx.post(issue_url).mock(
            return_value=httpx.Response(400, json=mock_issuance_error)
        )

        auth = CNAAuthClient(test_config)
        client = IssuanceClient(test_config, auth)

        with pytest.raises(CNAValidationError) as exc_info:
            client.issue_policy(
                sample_bop_request,
                branch_code="010",
                agent_id="123456",
            )

        assert "Quote not found" in str(exc_info.value)

        client.close()
        auth.close()

    @respx.mock
    def test_issue_policy_token_refresh(
        self, test_config, mock_token_response, sample_bop_request, mock_bop_issuance_success
    ):
        """Should refresh token on 401 and retry."""
        token_route = respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        issue_url = f"{test_config.base_url}/policy/small-business/quotes/options/issue-policy"
        issue_route = respx.post(issue_url).mock(
            side_effect=[
                httpx.Response(401, text="Unauthorized"),
                httpx.Response(200, json=mock_bop_issuance_success),
            ]
        )

        auth = CNAAuthClient(test_config)
        client = IssuanceClient(test_config, auth)

        response = client.issue_policy(
            sample_bop_request,
            branch_code="010",
            agent_id="123456",
        )

        assert response.is_success
        assert token_route.call_count == 2  # Initial + refresh
        assert issue_route.call_count == 2  # Initial + retry

        client.close()
        auth.close()

    @respx.mock
    def test_issue_bop_policy_alias(
        self, test_config, mock_token_response, sample_bop_request, mock_bop_issuance_success
    ):
        """issue_bop_policy should work as alias for issue_policy."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        issue_url = f"{test_config.base_url}/policy/small-business/quotes/options/issue-policy"
        respx.post(issue_url).mock(
            return_value=httpx.Response(200, json=mock_bop_issuance_success)
        )

        auth = CNAAuthClient(test_config)
        client = IssuanceClient(test_config, auth)

        response = client.issue_bop_policy(
            sample_bop_request,
            branch_code="010",
            agent_id="123456",
        )

        assert response.is_success

        client.close()
        auth.close()

    @respx.mock
    def test_issue_wc_policy_alias(
        self, test_config, mock_token_response, sample_wc_request, mock_wc_issuance_success
    ):
        """issue_wc_policy should work as alias for issue_policy."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        issue_url = f"{test_config.base_url}/policy/small-business/quotes/options/issue-policy"
        respx.post(issue_url).mock(
            return_value=httpx.Response(200, json=mock_wc_issuance_success)
        )

        auth = CNAAuthClient(test_config)
        client = IssuanceClient(test_config, auth)

        response = client.issue_wc_policy(
            sample_wc_request,
            branch_code="010",
            agent_id="654321",
        )

        assert response.is_success

        client.close()
        auth.close()

    @respx.mock
    def test_issue_policy_with_raw_dict(
        self, test_config, mock_token_response, mock_bop_issuance_success
    ):
        """Should accept raw dict as request."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        issue_url = f"{test_config.base_url}/policy/small-business/quotes/options/issue-policy"
        respx.post(issue_url).mock(
            return_value=httpx.Response(200, json=mock_bop_issuance_success)
        )

        auth = CNAAuthClient(test_config)
        client = IssuanceClient(test_config, auth)

        raw_request = {
            "SignonRq": {"SignonPswd": {"CustId": {"CustLoginId": "TEST"}}},
            "InsuranceSvcRq": [{"BOPPolicyQuoteInqRq": [{}]}]
        }

        response = client.issue_policy(
            raw_request,
            branch_code="010",
            agent_id="123456",
        )

        assert response.is_success

        client.close()
        auth.close()


class TestRequestConversion:
    """Tests for quote-to-issuance request conversion."""

    def test_convert_bop_request(self):
        """Should convert BOP quote request to add request."""
        client = IssuanceClient.__new__(IssuanceClient)

        data = {
            "SignonRq": {"SignonPswd": {"CustId": {"CustLoginId": "TEST"}}},
            "InsuranceSvcRq": [{
                "BOPPolicyQuoteInqRq": [{"Producer": [{}]}]
            }]
        }

        converted = client._convert_to_issuance_request(data)

        assert "BOPPolicyAddRq" in converted["InsuranceSvcRq"][0]
        assert "BOPPolicyQuoteInqRq" not in converted["InsuranceSvcRq"][0]
        assert converted["InsuranceSvcRq"][0]["BOPPolicyAddRq"] == [{"Producer": [{}]}]

    def test_convert_wc_request(self):
        """Should convert WC quote request to add request."""
        client = IssuanceClient.__new__(IssuanceClient)

        data = {
            "SignonRq": {"SignonPswd": {"CustId": {"CustLoginId": "TEST"}}},
            "InsuranceSvcRq": [{
                "WorkCompPolicyQuoteInqRq": [{"Producer": [{}]}]
            }]
        }

        converted = client._convert_to_issuance_request(data)

        assert "WorkCompPolicyAddRq" in converted["InsuranceSvcRq"][0]
        assert "WorkCompPolicyQuoteInqRq" not in converted["InsuranceSvcRq"][0]

    def test_convert_preserves_other_fields(self):
        """Should preserve fields not related to request type."""
        client = IssuanceClient.__new__(IssuanceClient)

        data = {
            "SignonRq": {"SignonPswd": {"CustId": {"CustLoginId": "TEST"}}},
            "InsuranceSvcRq": [{
                "BOPPolicyQuoteInqRq": [{"Producer": [{}]}],
                "OtherField": "preserved"
            }]
        }

        converted = client._convert_to_issuance_request(data)

        assert converted["SignonRq"]["SignonPswd"]["CustId"]["CustLoginId"] == "TEST"
        assert converted["InsuranceSvcRq"][0]["OtherField"] == "preserved"
