"""Pydantic models for CNA API quote responses."""

from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class QuoteStatus(str, Enum):
    """Possible quote response statuses."""
    SUCCESS = "success"
    REFERRAL = "referral"
    REJECTION = "rejection"
    ERROR = "error"


class ValueWrapper(BaseModel):
    """CNA APIs wrap values in {"value": X} objects."""
    value: Any


class MsgStatus(BaseModel):
    """Message status from API response."""
    MsgStatusCd: Optional[ValueWrapper] = None
    MsgStatusDesc: Optional[ValueWrapper] = None
    MsgErrorCd: Optional[ValueWrapper] = None

    @property
    def status_code(self) -> Optional[str]:
        if self.MsgStatusCd:
            return str(self.MsgStatusCd.value)
        return None

    @property
    def description(self) -> Optional[str]:
        if self.MsgStatusDesc:
            return str(self.MsgStatusDesc.value)
        return None

    @property
    def error_code(self) -> Optional[str]:
        if self.MsgErrorCd:
            return str(self.MsgErrorCd.value)
        return None


class ExtendedStatus(BaseModel):
    """Extended status information with details."""
    ExtendedStatusCd: Optional[ValueWrapper] = None
    ExtendedStatusDesc: Optional[ValueWrapper] = None

    @property
    def code(self) -> Optional[str]:
        if self.ExtendedStatusCd:
            return str(self.ExtendedStatusCd.value)
        return None

    @property
    def description(self) -> Optional[str]:
        if self.ExtendedStatusDesc:
            return str(self.ExtendedStatusDesc.value)
        return None


class ValidationError(BaseModel):
    """Single validation error from API."""
    field: Optional[str] = None
    message: Optional[str] = None
    code: Optional[str] = None


class PremiumAmount(BaseModel):
    """Premium amount details."""
    Amt: Optional[ValueWrapper] = None
    CurrencyCd: Optional[ValueWrapper] = None

    @property
    def amount(self) -> Optional[float]:
        if self.Amt:
            return float(self.Amt.value)
        return None


class CoveragePremium(BaseModel):
    """Premium for a specific coverage."""
    CoverageCd: Optional[ValueWrapper] = None
    PremiumAmt: Optional[PremiumAmount] = None
    WrittenPremiumAmt: Optional[PremiumAmount] = None

    @property
    def coverage_code(self) -> Optional[str]:
        if self.CoverageCd:
            return str(self.CoverageCd.value)
        return None

    @property
    def premium(self) -> Optional[float]:
        if self.PremiumAmt:
            return self.PremiumAmt.amount
        if self.WrittenPremiumAmt:
            return self.WrittenPremiumAmt.amount
        return None


class PolicySummary(BaseModel):
    """Summary of policy from quote response."""
    PolicyNumber: Optional[ValueWrapper] = None
    QuoteNumber: Optional[ValueWrapper] = None
    PolicyStatusCd: Optional[ValueWrapper] = None
    EffectiveDt: Optional[ValueWrapper] = None
    ExpirationDt: Optional[ValueWrapper] = None
    TotalPremiumAmt: Optional[PremiumAmount] = None

    @property
    def policy_number(self) -> Optional[str]:
        if self.PolicyNumber:
            return str(self.PolicyNumber.value)
        return None

    @property
    def quote_number(self) -> Optional[str]:
        if self.QuoteNumber:
            return str(self.QuoteNumber.value)
        return None

    @property
    def status(self) -> Optional[str]:
        if self.PolicyStatusCd:
            return str(self.PolicyStatusCd.value)
        return None

    @property
    def total_premium(self) -> Optional[float]:
        if self.TotalPremiumAmt:
            return self.TotalPremiumAmt.amount
        return None


class ReferralReason(BaseModel):
    """Reason for underwriting referral."""
    ReasonCd: Optional[ValueWrapper] = None
    ReasonDesc: Optional[ValueWrapper] = None

    @property
    def code(self) -> Optional[str]:
        if self.ReasonCd:
            return str(self.ReasonCd.value)
        return None

    @property
    def description(self) -> Optional[str]:
        if self.ReasonDesc:
            return str(self.ReasonDesc.value)
        return None


class RejectionReason(BaseModel):
    """Reason for quote rejection/decline."""
    ReasonCd: Optional[ValueWrapper] = None
    ReasonDesc: Optional[ValueWrapper] = None

    @property
    def code(self) -> Optional[str]:
        if self.ReasonCd:
            return str(self.ReasonCd.value)
        return None

    @property
    def description(self) -> Optional[str]:
        if self.ReasonDesc:
            return str(self.ReasonDesc.value)
        return None


class QuoteResponse(BaseModel):
    """
    Parsed quote response from CNA API.

    This is a normalized representation of the API response,
    regardless of whether it was a success, referral, rejection, or error.
    """
    status: QuoteStatus
    raw_response: dict = Field(default_factory=dict)

    # Success fields
    quote_number: Optional[str] = None
    policy_number: Optional[str] = None
    total_premium: Optional[float] = None
    effective_date: Optional[str] = None
    expiration_date: Optional[str] = None
    coverage_premiums: list[CoveragePremium] = Field(default_factory=list)

    # Referral fields
    referral_reasons: list[ReferralReason] = Field(default_factory=list)

    # Rejection fields
    rejection_reasons: list[RejectionReason] = Field(default_factory=list)

    # Error fields
    validation_errors: list[ValidationError] = Field(default_factory=list)
    error_message: Optional[str] = None
    error_code: Optional[str] = None

    # Message status
    message_status: Optional[MsgStatus] = None
    extended_statuses: list[ExtendedStatus] = Field(default_factory=list)

    @property
    def is_success(self) -> bool:
        """Check if quote was successful."""
        return self.status == QuoteStatus.SUCCESS

    @property
    def is_referral(self) -> bool:
        """Check if quote was referred for underwriting review."""
        return self.status == QuoteStatus.REFERRAL

    @property
    def is_rejection(self) -> bool:
        """Check if quote was rejected/declined."""
        return self.status == QuoteStatus.REJECTION

    @property
    def is_error(self) -> bool:
        """Check if there was an error processing the quote."""
        return self.status == QuoteStatus.ERROR

    def get_error_messages(self) -> list[str]:
        """Get all error messages from the response."""
        messages = []
        if self.error_message:
            messages.append(self.error_message)
        for err in self.validation_errors:
            if err.message:
                messages.append(f"{err.field}: {err.message}" if err.field else err.message)
        for status in self.extended_statuses:
            if status.description:
                messages.append(status.description)
        return messages

    def get_referral_messages(self) -> list[str]:
        """Get all referral reason messages."""
        return [r.description for r in self.referral_reasons if r.description]

    def get_rejection_messages(self) -> list[str]:
        """Get all rejection reason messages."""
        return [r.description for r in self.rejection_reasons if r.description]

    @classmethod
    def from_api_response(cls, data: dict, http_status: int = 200) -> "QuoteResponse":
        """
        Parse an API response into a QuoteResponse.

        This method handles the various response formats from the CNA API
        and normalizes them into a consistent structure.

        Args:
            data: Raw JSON response from the API
            http_status: HTTP status code from the response

        Returns:
            Parsed QuoteResponse
        """
        # Handle HTTP-level errors
        if http_status >= 400:
            return cls._parse_error_response(data, http_status)

        # Try to find the response content in the nested structure
        # CNA responses are typically: InsuranceSvcRs -> BOPPolicyQuoteInqRs or WorkCompPolicyQuoteInqRs
        insurance_svc_rs = data.get("InsuranceSvcRs", [])
        if insurance_svc_rs and len(insurance_svc_rs) > 0:
            svc_rs = insurance_svc_rs[0]

            # Check for BOP response
            bop_rs = svc_rs.get("BOPPolicyQuoteInqRs", [])
            if bop_rs:
                return cls._parse_quote_response(bop_rs[0], data)

            # Check for WC response
            wc_rs = svc_rs.get("WorkCompPolicyQuoteInqRs", [])
            if wc_rs:
                return cls._parse_quote_response(wc_rs[0], data)

        # Check for error response at top level
        if "error" in data or "errors" in data:
            return cls._parse_error_response(data, http_status)

        # If we can't parse it, return as unknown success
        return cls(
            status=QuoteStatus.SUCCESS,
            raw_response=data,
        )

    @classmethod
    def _parse_quote_response(cls, quote_data: dict, full_response: dict) -> "QuoteResponse":
        """Parse a quote-specific response."""
        # Check MsgStatus for the response status
        msg_status = None
        status_code = None

        msg_status_data = quote_data.get("MsgStatus", {})
        if msg_status_data:
            msg_status = MsgStatus(**msg_status_data)
            status_code = msg_status.status_code

        # Parse extended statuses
        extended_statuses = []
        for ext in quote_data.get("ExtendedStatus", []):
            extended_statuses.append(ExtendedStatus(**ext))

        # Determine the quote status based on response indicators
        quote_status = cls._determine_status(quote_data, status_code, extended_statuses)

        # Parse policy summary if present
        policy_summary = quote_data.get("CommlPolicy", {})
        quote_number = None
        policy_number = None
        total_premium = None
        effective_date = None
        expiration_date = None

        if policy_summary:
            if "QuoteNumber" in policy_summary:
                quote_number = str(policy_summary["QuoteNumber"].get("value", ""))
            if "PolicyNumber" in policy_summary:
                policy_number = str(policy_summary["PolicyNumber"].get("value", ""))

            contract_term = policy_summary.get("ContractTerm", {})
            if contract_term:
                if "EffectiveDt" in contract_term:
                    effective_date = str(contract_term["EffectiveDt"].get("value", ""))
                if "ExpirationDt" in contract_term:
                    expiration_date = str(contract_term["ExpirationDt"].get("value", ""))

            # Get total premium
            if "TotalPremiumAmt" in policy_summary:
                amt = policy_summary["TotalPremiumAmt"].get("Amt", {})
                if amt:
                    total_premium = float(amt.get("value", 0))

        # Parse referral reasons
        referral_reasons = []
        for reason in quote_data.get("ReferralReason", []):
            referral_reasons.append(ReferralReason(**reason))

        # Parse rejection reasons
        rejection_reasons = []
        for reason in quote_data.get("RejectionReason", []):
            rejection_reasons.append(RejectionReason(**reason))
        for reason in quote_data.get("DeclineReason", []):
            rejection_reasons.append(RejectionReason(**reason))

        return cls(
            status=quote_status,
            raw_response=full_response,
            quote_number=quote_number,
            policy_number=policy_number,
            total_premium=total_premium,
            effective_date=effective_date,
            expiration_date=expiration_date,
            message_status=msg_status,
            extended_statuses=extended_statuses,
            referral_reasons=referral_reasons,
            rejection_reasons=rejection_reasons,
        )

    @classmethod
    def _determine_status(
        cls,
        quote_data: dict,
        status_code: Optional[str],
        extended_statuses: list[ExtendedStatus],
    ) -> QuoteStatus:
        """Determine the quote status from response indicators."""
        # Check for explicit status codes
        if status_code:
            status_lower = status_code.lower()
            if status_lower in ("success", "complete", "0"):
                # Check for referral indicators
                if quote_data.get("ReferralReason") or quote_data.get("ReferralInd"):
                    return QuoteStatus.REFERRAL
                return QuoteStatus.SUCCESS
            elif status_lower in ("referral", "refer", "pending"):
                return QuoteStatus.REFERRAL
            elif status_lower in ("rejection", "reject", "decline", "declined"):
                return QuoteStatus.REJECTION
            elif status_lower in ("error", "failure", "failed"):
                return QuoteStatus.ERROR

        # Check extended statuses
        for ext in extended_statuses:
            if ext.code:
                code_lower = ext.code.lower()
                if "refer" in code_lower:
                    return QuoteStatus.REFERRAL
                elif "reject" in code_lower or "decline" in code_lower:
                    return QuoteStatus.REJECTION
                elif "error" in code_lower:
                    return QuoteStatus.ERROR

        # Check for presence of certain fields
        if quote_data.get("ReferralReason") or quote_data.get("ReferralInd"):
            return QuoteStatus.REFERRAL
        if quote_data.get("RejectionReason") or quote_data.get("DeclineReason"):
            return QuoteStatus.REJECTION

        # Default to success if we got this far
        return QuoteStatus.SUCCESS

    @classmethod
    def _parse_error_response(cls, data: dict, http_status: int) -> "QuoteResponse":
        """Parse an error response."""
        validation_errors = []
        error_message = None
        error_code = None

        # Handle various error formats
        if "error" in data:
            error_message = data["error"]
        if "message" in data:
            error_message = data["message"]
        if "errorCode" in data:
            error_code = data["errorCode"]

        # Handle validation errors array
        errors = data.get("errors", [])
        for err in errors:
            if isinstance(err, dict):
                validation_errors.append(
                    ValidationError(
                        field=err.get("field"),
                        message=err.get("message") or err.get("description"),
                        code=err.get("code") or err.get("errorCode"),
                    )
                )
            elif isinstance(err, str):
                validation_errors.append(ValidationError(message=err))

        # If no specific error, use HTTP status
        if not error_message and not validation_errors:
            error_message = f"HTTP {http_status} error"

        return cls(
            status=QuoteStatus.ERROR,
            raw_response=data,
            error_message=error_message,
            error_code=error_code,
            validation_errors=validation_errors,
        )
