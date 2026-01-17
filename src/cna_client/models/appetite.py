"""Pydantic models for Appetite API responses."""

from typing import Optional
from pydantic import BaseModel, Field


class ValueWrapper(BaseModel):
    """CNA APIs often wrap values in {"value": ...} objects."""

    value: str | int | float | bool


class StateExclusion(BaseModel):
    """State exclusion for a question or classification."""

    StateProvCd: Optional[ValueWrapper] = None


class ResponseAction(BaseModel):
    """
    Response action for an underwriting question.

    Defines what happens based on the answer (Accept, Refer, Reject).
    """

    UnderwritingDecisionCd: Optional[ValueWrapper] = None
    YesNoCd: Optional[ValueWrapper] = None
    com_cna_ConditionalQuestionCd: Optional[list[ValueWrapper]] = Field(
        default=None, alias="com.cna_ConditionalQuestionCd"
    )
    com_cna_NextLevelQuestionCd: Optional[list[ValueWrapper]] = Field(
        default=None, alias="com.cna_NextLevelQuestionCd"
    )

    model_config = {"populate_by_name": True}


class ResponseInfo(BaseModel):
    """Response information containing possible response actions."""

    com_cna_ResponseAction: Optional[list[ResponseAction]] = Field(
        default=None, alias="com.cna_ResponseAction"
    )

    model_config = {"populate_by_name": True}


class UnderwritingQuestion(BaseModel):
    """
    Underwriting question from the Appetite API.

    Questions must be answered during quote submission. The response
    actions define whether certain answers lead to acceptance, referral,
    or rejection.
    """

    com_cna_QuestionCd: Optional[ValueWrapper] = Field(
        default=None, alias="com.cna_QuestionCd"
    )
    com_cna_QuestionText: Optional[ValueWrapper] = Field(
        default=None, alias="com.cna_QuestionText"
    )
    com_cna_QuestionIntention: Optional[ValueWrapper] = Field(
        default=None, alias="com.cna_QuestionIntention"
    )
    com_cna_ExcludedStatesList: Optional[list[StateExclusion]] = Field(
        default=None, alias="com.cna_ExcludedStatesList"
    )
    com_cna_ResponseInfo: Optional[ResponseInfo] = Field(
        default=None, alias="com.cna_ResponseInfo"
    )

    model_config = {"populate_by_name": True}

    @property
    def question_code(self) -> Optional[str]:
        """Get the question code as a string."""
        if self.com_cna_QuestionCd:
            return str(self.com_cna_QuestionCd.value)
        return None

    @property
    def question_text(self) -> Optional[str]:
        """Get the question text."""
        if self.com_cna_QuestionText:
            return str(self.com_cna_QuestionText.value)
        return None

    @property
    def excluded_states(self) -> list[str]:
        """Get list of excluded state codes."""
        if not self.com_cna_ExcludedStatesList:
            return []
        return [
            str(s.StateProvCd.value)
            for s in self.com_cna_ExcludedStatesList
            if s.StateProvCd
        ]


class UnderwritingStatement(BaseModel):
    """
    Underwriting statement from the Appetite API.

    Statements are attestations that must be acknowledged during quote submission.
    """

    com_cna_StatementCd: Optional[ValueWrapper] = Field(
        default=None, alias="com.cna_StatementCd"
    )
    com_cna_StatementText: Optional[ValueWrapper] = Field(
        default=None, alias="com.cna_StatementText"
    )
    com_cna_ExcludedStatesList: Optional[list[StateExclusion]] = Field(
        default=None, alias="com.cna_ExcludedStatesList"
    )

    model_config = {"populate_by_name": True}

    @property
    def statement_code(self) -> Optional[str]:
        """Get the statement code as a string."""
        if self.com_cna_StatementCd:
            return str(self.com_cna_StatementCd.value)
        return None

    @property
    def statement_text(self) -> Optional[str]:
        """Get the statement text."""
        if self.com_cna_StatementText:
            return str(self.com_cna_StatementText.value)
        return None


class AppetiteInfo(BaseModel):
    """
    Appetite information for a classification.

    Contains flags indicating which lines of business are available.
    """

    bopAppetiteInd: Optional[bool] = None
    wcAppetiteInd: Optional[bool] = None
    quoteAdvantageInd: Optional[bool] = None


class Classification(BaseModel):
    """
    Business classification (SIC code) from the Appetite API.

    Classifications define the type of business and determine
    available coverages, questions, and underwriting requirements.
    """

    sicCd: Optional[str] = None
    sicDesc: Optional[str] = None
    naicsCd: Optional[str] = None
    naicsDesc: Optional[str] = None
    glClassCd: Optional[str] = None
    glClassDesc: Optional[str] = None
    premiumBasisCd: Optional[str] = None
    premiumBasisDesc: Optional[str] = None
    appetiteInfo: Optional[AppetiteInfo] = None

    # Underwriting info (when uwInfoFlag=true)
    com_cna_UnderwritingQuestion: Optional[list[UnderwritingQuestion]] = Field(
        default=None, alias="com.cna_UnderwritingQuestion"
    )
    com_cna_UnderwritingStatement: Optional[list[UnderwritingStatement]] = Field(
        default=None, alias="com.cna_UnderwritingStatement"
    )

    model_config = {"populate_by_name": True}

    @property
    def sic_code(self) -> Optional[str]:
        """Get the SIC code."""
        return self.sicCd

    @property
    def description(self) -> Optional[str]:
        """Get the SIC description."""
        return self.sicDesc

    @property
    def has_bop_appetite(self) -> bool:
        """Check if BOP is available for this classification."""
        return self.appetiteInfo.bopAppetiteInd if self.appetiteInfo else False

    @property
    def has_wc_appetite(self) -> bool:
        """Check if WC is available for this classification."""
        return self.appetiteInfo.wcAppetiteInd if self.appetiteInfo else False


class ClassificationSearchResult(BaseModel):
    """Result from classification search endpoint."""

    classifications: list[Classification] = Field(default_factory=list)
    totalCount: Optional[int] = None

    @classmethod
    def from_api_response(cls, data: dict | list) -> "ClassificationSearchResult":
        """
        Parse API response into ClassificationSearchResult.

        The API may return either a list of classifications or
        an object with a classifications array.
        """
        if isinstance(data, list):
            return cls(classifications=data, totalCount=len(data))

        if "classifications" in data:
            return cls(
                classifications=data["classifications"],
                totalCount=data.get("totalCount", len(data["classifications"])),
            )

        # Single classification response
        return cls(classifications=[Classification(**data)], totalCount=1)
