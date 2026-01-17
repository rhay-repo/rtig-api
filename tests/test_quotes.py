"""Tests for Quote API client."""

from datetime import date

import pytest
import httpx
import respx

from cna_client.auth import CNAAuthClient
from cna_client.builders import BOPQuoteRequestBuilder, WCQuoteRequestBuilder
from cna_client.config import CNAConfig, Environment
from cna_client.exceptions import CNAValidationError, CNAReferralError, CNARejectionError
from cna_client.quotes import QuoteClient
from cna_client.models.response import QuoteResponse, QuoteStatus


@pytest.fixture
def quote_client(test_config, mock_token_response):
    """Create a QuoteClient with mocked auth."""
    with respx.mock:
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        auth = CNAAuthClient(test_config)
        client = QuoteClient(test_config, auth)
        yield client
        client.close()
        auth.close()


@pytest.fixture
def sample_bop_request():
    """Create a sample BOP request."""
    return (
        BOPQuoteRequestBuilder()
        .set_client_info("TEST", "CNA", "Test App")
        .set_business_info("Test Business", "123456789", "56990_53")
        .set_mailing_address("123 Main St", "Chicago", "IL", "60601")
        .set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
        .add_location("L1", "123 Main St", "Chicago", "IL", "60601")
        .add_question_answer("UWSTMT", "YES")
        .build()
    )


@pytest.fixture
def mock_success_response():
    """Sample successful quote response."""
    return {
        "InsuranceSvcRs": [{
            "BOPPolicyQuoteInqRs": [{
                "MsgStatus": {
                    "MsgStatusCd": {"value": "Success"},
                    "MsgStatusDesc": {"value": "Quote processed successfully"}
                },
                "CommlPolicy": {
                    "QuoteNumber": {"value": "Q123456789"},
                    "PolicyNumber": {"value": "BOP-2024-001"},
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
def mock_referral_response():
    """Sample referral response."""
    return {
        "InsuranceSvcRs": [{
            "BOPPolicyQuoteInqRs": [{
                "MsgStatus": {
                    "MsgStatusCd": {"value": "Referral"},
                    "MsgStatusDesc": {"value": "Quote requires underwriting review"}
                },
                "ReferralReason": [{
                    "ReasonCd": {"value": "UW001"},
                    "ReasonDesc": {"value": "Loss history exceeds guidelines"}
                }, {
                    "ReasonCd": {"value": "UW002"},
                    "ReasonDesc": {"value": "Building age requires review"}
                }],
                "CommlPolicy": {
                    "QuoteNumber": {"value": "Q123456790"}
                }
            }]
        }]
    }


@pytest.fixture
def mock_rejection_response():
    """Sample rejection response."""
    return {
        "InsuranceSvcRs": [{
            "BOPPolicyQuoteInqRs": [{
                "MsgStatus": {
                    "MsgStatusCd": {"value": "Decline"},
                    "MsgStatusDesc": {"value": "Quote declined"}
                },
                "RejectionReason": [{
                    "ReasonCd": {"value": "DEC001"},
                    "ReasonDesc": {"value": "Business class not eligible"}
                }]
            }]
        }]
    }


@pytest.fixture
def mock_validation_error_response():
    """Sample validation error response."""
    return {
        "errors": [
            {
                "field": "InsuredOrPrincipal.BusinessInfo.SICCd",
                "message": "Invalid SIC code",
                "code": "VAL001"
            },
            {
                "field": "CommlPolicy.ContractTerm.EffectiveDt",
                "message": "Effective date must be in the future",
                "code": "VAL002"
            }
        ]
    }


class TestQuoteResponse:
    """Tests for QuoteResponse parsing."""

    def test_parse_success_response(self, mock_success_response):
        """Should parse a successful quote response."""
        response = QuoteResponse.from_api_response(mock_success_response)

        assert response.is_success
        assert response.quote_number == "Q123456789"
        assert response.policy_number == "BOP-2024-001"
        assert response.total_premium == 2500.00
        assert response.effective_date == "2024-01-01"
        assert response.expiration_date == "2025-01-01"

    def test_parse_referral_response(self, mock_referral_response):
        """Should parse a referral response."""
        response = QuoteResponse.from_api_response(mock_referral_response)

        assert response.is_referral
        assert response.quote_number == "Q123456790"
        assert len(response.referral_reasons) == 2
        messages = response.get_referral_messages()
        assert "Loss history exceeds guidelines" in messages
        assert "Building age requires review" in messages

    def test_parse_rejection_response(self, mock_rejection_response):
        """Should parse a rejection response."""
        response = QuoteResponse.from_api_response(mock_rejection_response)

        assert response.is_rejection
        assert len(response.rejection_reasons) == 1
        messages = response.get_rejection_messages()
        assert "Business class not eligible" in messages

    def test_parse_error_response(self, mock_validation_error_response):
        """Should parse an error response."""
        response = QuoteResponse.from_api_response(mock_validation_error_response, http_status=400)

        assert response.is_error
        assert len(response.validation_errors) == 2
        messages = response.get_error_messages()
        assert any("Invalid SIC code" in m for m in messages)

    def test_status_properties(self):
        """Should provide correct status properties."""
        success = QuoteResponse(status=QuoteStatus.SUCCESS)
        assert success.is_success
        assert not success.is_referral
        assert not success.is_rejection
        assert not success.is_error

        referral = QuoteResponse(status=QuoteStatus.REFERRAL)
        assert not referral.is_success
        assert referral.is_referral

        rejection = QuoteResponse(status=QuoteStatus.REJECTION)
        assert not rejection.is_success
        assert rejection.is_rejection

        error = QuoteResponse(status=QuoteStatus.ERROR)
        assert not error.is_success
        assert error.is_error


class TestQuoteClient:
    """Tests for QuoteClient class."""

    @respx.mock
    def test_submit_quote_success(
        self, test_config, mock_token_response, sample_bop_request, mock_success_response
    ):
        """Should submit a quote and return success response."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        respx.post(f"{test_config.base_url}/policy/small-business/quotes").mock(
            return_value=httpx.Response(200, json=mock_success_response)
        )

        auth = CNAAuthClient(test_config)
        client = QuoteClient(test_config, auth)

        response = client.submit_quote(sample_bop_request)

        assert response.is_success
        assert response.quote_number == "Q123456789"
        assert response.total_premium == 2500.00

        client.close()
        auth.close()

    @respx.mock
    def test_submit_quote_referral(
        self, test_config, mock_token_response, sample_bop_request, mock_referral_response
    ):
        """Should handle referral response."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        respx.post(f"{test_config.base_url}/policy/small-business/quotes").mock(
            return_value=httpx.Response(200, json=mock_referral_response)
        )

        auth = CNAAuthClient(test_config)
        client = QuoteClient(test_config, auth)

        response = client.submit_quote(sample_bop_request)

        assert response.is_referral
        assert len(response.referral_reasons) == 2

        client.close()
        auth.close()

    @respx.mock
    def test_submit_quote_referral_raises(
        self, test_config, mock_token_response, sample_bop_request, mock_referral_response
    ):
        """Should raise CNAReferralError when raise_on_referral=True."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        respx.post(f"{test_config.base_url}/policy/small-business/quotes").mock(
            return_value=httpx.Response(200, json=mock_referral_response)
        )

        auth = CNAAuthClient(test_config)
        client = QuoteClient(test_config, auth)

        with pytest.raises(CNAReferralError) as exc_info:
            client.submit_quote(sample_bop_request, raise_on_referral=True)

        assert "Loss history" in str(exc_info.value)

        client.close()
        auth.close()

    @respx.mock
    def test_submit_quote_rejection_raises(
        self, test_config, mock_token_response, sample_bop_request, mock_rejection_response
    ):
        """Should raise CNARejectionError when raise_on_rejection=True."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        respx.post(f"{test_config.base_url}/policy/small-business/quotes").mock(
            return_value=httpx.Response(200, json=mock_rejection_response)
        )

        auth = CNAAuthClient(test_config)
        client = QuoteClient(test_config, auth)

        with pytest.raises(CNARejectionError) as exc_info:
            client.submit_quote(sample_bop_request, raise_on_rejection=True)

        assert "not eligible" in str(exc_info.value)

        client.close()
        auth.close()

    @respx.mock
    def test_submit_quote_validation_error(
        self, test_config, mock_token_response, sample_bop_request, mock_validation_error_response
    ):
        """Should raise CNAValidationError for validation errors."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        respx.post(f"{test_config.base_url}/policy/small-business/quotes").mock(
            return_value=httpx.Response(400, json=mock_validation_error_response)
        )

        auth = CNAAuthClient(test_config)
        client = QuoteClient(test_config, auth)

        with pytest.raises(CNAValidationError) as exc_info:
            client.submit_quote(sample_bop_request)

        assert "Invalid SIC code" in str(exc_info.value)

        client.close()
        auth.close()

    @respx.mock
    def test_submit_quote_token_refresh(
        self, test_config, mock_token_response, sample_bop_request, mock_success_response
    ):
        """Should refresh token on 401 and retry."""
        token_route = respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        quote_route = respx.post(f"{test_config.base_url}/policy/small-business/quotes").mock(
            side_effect=[
                httpx.Response(401, text="Unauthorized"),
                httpx.Response(200, json=mock_success_response),
            ]
        )

        auth = CNAAuthClient(test_config)
        client = QuoteClient(test_config, auth)

        response = client.submit_quote(sample_bop_request)

        assert response.is_success
        assert token_route.call_count == 2  # Initial + refresh
        assert quote_route.call_count == 2  # Initial + retry

        client.close()
        auth.close()

    @respx.mock
    def test_submit_bop_quote_alias(
        self, test_config, mock_token_response, sample_bop_request, mock_success_response
    ):
        """submit_bop_quote should work as alias for submit_quote."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        respx.post(f"{test_config.base_url}/policy/small-business/quotes").mock(
            return_value=httpx.Response(200, json=mock_success_response)
        )

        auth = CNAAuthClient(test_config)
        client = QuoteClient(test_config, auth)

        response = client.submit_bop_quote(sample_bop_request)

        assert response.is_success

        client.close()
        auth.close()

    @respx.mock
    def test_submit_raw_dict_request(
        self, test_config, mock_token_response, mock_success_response
    ):
        """Should accept raw dict as request."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        respx.post(f"{test_config.base_url}/policy/small-business/quotes").mock(
            return_value=httpx.Response(200, json=mock_success_response)
        )

        auth = CNAAuthClient(test_config)
        client = QuoteClient(test_config, auth)

        raw_request = {
            "SignonRq": {"SignonPswd": {"CustId": {"CustLoginId": "TEST"}}},
            "InsuranceSvcRq": [{"BOPPolicyQuoteInqRq": [{}]}]
        }

        response = client.submit_quote(raw_request)

        assert response.is_success

        client.close()
        auth.close()
