"""Tests for Appetite API client."""

import pytest
import httpx
import respx

from cna_client.appetite import AppetiteClient
from cna_client.auth import CNAAuthClient
from cna_client.config import CNAConfig, Environment
from cna_client.exceptions import CNAAPIError
from cna_client.models.appetite import Classification, UnderwritingQuestion


@pytest.fixture
def appetite_client(test_config, mock_token_response):
    """Create an AppetiteClient with mocked auth."""
    with respx.mock:
        # Mock token endpoint for auth
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )

        auth = CNAAuthClient(test_config)
        client = AppetiteClient(test_config, auth)
        yield client
        client.close()
        auth.close()


@pytest.fixture
def mock_classification():
    """Sample classification response."""
    return {
        "sicCd": "56990_53",
        "sicDesc": "Retail Stores - Pet Shops",
        "naicsCd": "453910",
        "naicsDesc": "Pet and Pet Supplies Stores",
        "glClassCd": "56319E",
        "glClassDesc": "Clothing Stores - Athletic",
        "premiumBasisCd": "GrSales",
        "premiumBasisDesc": "Gross Sales",
        "appetiteInfo": {
            "bopAppetiteInd": True,
            "wcAppetiteInd": True,
            "quoteAdvantageInd": True,
        },
    }


@pytest.fixture
def mock_classifications_list(mock_classification):
    """Sample classification search response."""
    return [
        mock_classification,
        {
            "sicCd": "56990_54",
            "sicDesc": "Retail Stores - Pet Food Only",
            "naicsCd": "453910",
            "naicsDesc": "Pet and Pet Supplies Stores",
            "appetiteInfo": {
                "bopAppetiteInd": True,
                "wcAppetiteInd": False,
                "quoteAdvantageInd": True,
            },
        },
    ]


@pytest.fixture
def mock_underwriting_questions():
    """Sample underwriting questions response."""
    return {
        "com.cna_UnderwritingQuestion": [
            {
                "com.cna_QuestionCd": {"value": "WORK21352"},
                "com.cna_QuestionText": {
                    "value": "Are all animals sold vaccinated and healthy?"
                },
                "com.cna_QuestionIntention": {"value": "Prequel"},
                "com.cna_ExcludedStatesList": [
                    {"StateProvCd": {"value": "CA"}},
                ],
                "com.cna_ResponseInfo": {
                    "com.cna_ResponseAction": [
                        {
                            "UnderwritingDecisionCd": {"value": "Accept"},
                            "YesNoCd": {"value": "YES"},
                        },
                        {
                            "UnderwritingDecisionCd": {"value": "Refer"},
                            "YesNoCd": {"value": "NO"},
                        },
                    ]
                },
            },
            {
                "com.cna_QuestionCd": {"value": "UWSTMT"},
                "com.cna_QuestionText": {
                    "value": "I agree to the underwriting statements."
                },
                "com.cna_QuestionIntention": {"value": "Statement"},
            },
        ]
    }


@pytest.fixture
def mock_underwriting_statements():
    """Sample underwriting statements response."""
    return {
        "com.cna_UnderwritingStatement": [
            {
                "com.cna_StatementCd": {"value": "STMT001"},
                "com.cna_StatementText": {
                    "value": "The applicant certifies that all information is accurate."
                },
            },
            {
                "com.cna_StatementCd": {"value": "STMT002"},
                "com.cna_StatementText": {
                    "value": "The applicant has no prior claims in the last 5 years."
                },
                "com.cna_ExcludedStatesList": [
                    {"StateProvCd": {"value": "NY"}},
                ],
            },
        ]
    }


class TestAppetiteClient:
    """Tests for AppetiteClient class."""

    @respx.mock
    def test_search_classifications(
        self, test_config, mock_token_response, mock_classifications_list
    ):
        """Should search classifications by keyword."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        respx.get(
            f"{test_config.base_url}/underwriting/small-business/appetite/classifications/search"
        ).mock(return_value=httpx.Response(200, json=mock_classifications_list))

        auth = CNAAuthClient(test_config)
        client = AppetiteClient(test_config, auth)

        results = client.search_classifications("pet", state="IL")

        assert len(results.classifications) == 2
        assert results.classifications[0].sic_code == "56990_53"
        assert results.classifications[0].description == "Retail Stores - Pet Shops"
        assert results.classifications[0].has_bop_appetite is True

        client.close()
        auth.close()

    @respx.mock
    def test_get_classification(
        self, test_config, mock_token_response, mock_classification
    ):
        """Should get a specific classification by SIC code."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        respx.get(
            f"{test_config.base_url}/underwriting/small-business/appetite/classifications/56990_53"
        ).mock(return_value=httpx.Response(200, json=mock_classification))

        auth = CNAAuthClient(test_config)
        client = AppetiteClient(test_config, auth)

        classification = client.get_classification("56990_53")

        assert classification.sic_code == "56990_53"
        assert classification.naicsCd == "453910"
        assert classification.has_bop_appetite is True
        assert classification.has_wc_appetite is True

        client.close()
        auth.close()

    @respx.mock
    def test_get_classification_returns_list(
        self, test_config, mock_token_response, mock_classification
    ):
        """Should handle API returning a list for single classification."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        respx.get(
            f"{test_config.base_url}/underwriting/small-business/appetite/classifications/56990_53"
        ).mock(return_value=httpx.Response(200, json=[mock_classification]))

        auth = CNAAuthClient(test_config)
        client = AppetiteClient(test_config, auth)

        classification = client.get_classification("56990_53")
        assert classification.sic_code == "56990_53"

        client.close()
        auth.close()

    @respx.mock
    def test_get_underwriting_questions(
        self, test_config, mock_token_response, mock_underwriting_questions
    ):
        """Should get underwriting questions for a SIC code."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        respx.get(
            f"{test_config.base_url}/underwriting/small-business/appetite/56990_53/underwriting-questions"
        ).mock(return_value=httpx.Response(200, json=mock_underwriting_questions))

        auth = CNAAuthClient(test_config)
        client = AppetiteClient(test_config, auth)

        questions = client.get_underwriting_questions("56990_53", state="IL")

        assert len(questions) == 2
        assert questions[0].question_code == "WORK21352"
        assert "vaccinated" in questions[0].question_text
        assert "CA" in questions[0].excluded_states

        client.close()
        auth.close()

    @respx.mock
    def test_get_underwriting_statements(
        self, test_config, mock_token_response, mock_underwriting_statements
    ):
        """Should get underwriting statements for a SIC code."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        respx.get(
            f"{test_config.base_url}/underwriting/small-business/appetite/56990_53/underwriting-statements"
        ).mock(return_value=httpx.Response(200, json=mock_underwriting_statements))

        auth = CNAAuthClient(test_config)
        client = AppetiteClient(test_config, auth)

        statements = client.get_underwriting_statements("56990_53")

        assert len(statements) == 2
        assert statements[0].statement_code == "STMT001"
        assert "certifies" in statements[0].statement_text

        client.close()
        auth.close()

    @respx.mock
    def test_api_error_handling(self, test_config, mock_token_response):
        """Should raise CNAAPIError on API error response."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        respx.get(
            f"{test_config.base_url}/underwriting/small-business/appetite/classifications/search"
        ).mock(
            return_value=httpx.Response(
                400, json={"error": "Invalid request"}
            )
        )

        auth = CNAAuthClient(test_config)
        client = AppetiteClient(test_config, auth)

        with pytest.raises(CNAAPIError) as exc_info:
            client.search_classifications("pet")

        assert exc_info.value.status_code == 400

        client.close()
        auth.close()

    @respx.mock
    def test_token_refresh_on_401(
        self, test_config, mock_token_response, mock_classifications_list
    ):
        """Should refresh token and retry on 401 response."""
        token_route = respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )

        # First request returns 401, second succeeds
        search_route = respx.get(
            f"{test_config.base_url}/underwriting/small-business/appetite/classifications/search"
        ).mock(
            side_effect=[
                httpx.Response(401, text="Unauthorized"),
                httpx.Response(200, json=mock_classifications_list),
            ]
        )

        auth = CNAAuthClient(test_config)
        client = AppetiteClient(test_config, auth)

        results = client.search_classifications("pet")

        # Should have fetched token twice (initial + refresh)
        assert token_route.call_count == 2
        # Should have made two search requests
        assert search_route.call_count == 2
        # Should still get results
        assert len(results.classifications) == 2

        client.close()
        auth.close()

    @respx.mock
    def test_search_with_naics(
        self, test_config, mock_token_response, mock_classifications_list
    ):
        """Should search by NAICS code."""
        respx.post(test_config.token_url).mock(
            return_value=httpx.Response(200, json=mock_token_response)
        )
        route = respx.get(
            f"{test_config.base_url}/underwriting/small-business/appetite/classifications/search"
        ).mock(return_value=httpx.Response(200, json=mock_classifications_list))

        auth = CNAAuthClient(test_config)
        client = AppetiteClient(test_config, auth)

        client.search_classifications("453910", search_by="naicsCd")

        # Verify the naicsCd parameter was used
        assert "naicsCd=453910" in str(route.calls.last.request.url)

        client.close()
        auth.close()


class TestClassificationModel:
    """Tests for Classification model."""

    def test_classification_properties(self, mock_classification):
        """Should provide convenient property accessors."""
        classification = Classification(**mock_classification)

        assert classification.sic_code == "56990_53"
        assert classification.description == "Retail Stores - Pet Shops"
        assert classification.has_bop_appetite is True
        assert classification.has_wc_appetite is True

    def test_classification_without_appetite_info(self):
        """Should handle missing appetite info."""
        classification = Classification(sicCd="12345", sicDesc="Test")

        assert classification.has_bop_appetite is False
        assert classification.has_wc_appetite is False


class TestUnderwritingQuestionModel:
    """Tests for UnderwritingQuestion model."""

    def test_question_properties(self):
        """Should provide convenient property accessors."""
        question = UnderwritingQuestion(
            **{
                "com.cna_QuestionCd": {"value": "WORK21352"},
                "com.cna_QuestionText": {"value": "Are animals healthy?"},
                "com.cna_ExcludedStatesList": [
                    {"StateProvCd": {"value": "CA"}},
                    {"StateProvCd": {"value": "NY"}},
                ],
            }
        )

        assert question.question_code == "WORK21352"
        assert question.question_text == "Are animals healthy?"
        assert question.excluded_states == ["CA", "NY"]

    def test_question_with_none_values(self):
        """Should handle None values gracefully."""
        question = UnderwritingQuestion()

        assert question.question_code is None
        assert question.question_text is None
        assert question.excluded_states == []
