"""Pydantic models for policy issuance requests and responses."""

from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field

from cna_client.models.common import ValueWrapper


class IssuanceStatus(str, Enum):
    """Possible issuance response statuses."""
    SUCCESS = "success"
    ERROR = "error"
    PENDING = "pending"


class PolicyInfo(BaseModel):
    """Policy information from issuance response."""
    PolicyNumber: Optional[ValueWrapper] = None
    QuoteNumber: Optional[ValueWrapper] = None
    PolicyStatusCd: Optional[ValueWrapper] = None
    EffectiveDt: Optional[ValueWrapper] = None
    ExpirationDt: Optional[ValueWrapper] = None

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


class IssuanceValidationError(BaseModel):
    """Single validation error from issuance API."""
    field: Optional[str] = None
    message: Optional[str] = None
    code: Optional[str] = None


class IssuanceResponse(BaseModel):
    """
    Parsed issuance response from CNA API.

    This is a normalized representation of the API response for policy issuance.
    """
    status: IssuanceStatus
    raw_response: dict = Field(default_factory=dict)

    # Success fields
    policy_number: Optional[str] = None
    quote_number: Optional[str] = None
    effective_date: Optional[str] = None
    expiration_date: Optional[str] = None
    policy_status: Optional[str] = None

    # Premium information
    total_premium: Optional[float] = None
    annual_premium: Optional[float] = None

    # Error fields
    validation_errors: list[IssuanceValidationError] = Field(default_factory=list)
    error_message: Optional[str] = None
    error_code: Optional[str] = None

    # Message status
    message_status_code: Optional[str] = None
    message_status_desc: Optional[str] = None

    @property
    def is_success(self) -> bool:
        """Check if policy was successfully issued."""
        return self.status == IssuanceStatus.SUCCESS

    @property
    def is_error(self) -> bool:
        """Check if there was an error issuing the policy."""
        return self.status == IssuanceStatus.ERROR

    @property
    def is_pending(self) -> bool:
        """Check if the issuance is pending."""
        return self.status == IssuanceStatus.PENDING

    def get_error_messages(self) -> list[str]:
        """Get all error messages from the response."""
        messages = []
        if self.error_message:
            messages.append(self.error_message)
        for err in self.validation_errors:
            if err.message:
                messages.append(f"{err.field}: {err.message}" if err.field else err.message)
        return messages

    @classmethod
    def from_api_response(cls, data: dict, http_status: int = 200) -> "IssuanceResponse":
        """
        Parse an API response into an IssuanceResponse.

        Args:
            data: Raw JSON response from the API
            http_status: HTTP status code from the response

        Returns:
            Parsed IssuanceResponse
        """
        # Handle HTTP-level errors
        if http_status >= 400:
            return cls._parse_error_response(data, http_status)

        # Try to find the response content in the nested structure
        # CNA responses are typically: InsuranceSvcRs -> BOPPolicyAddRs or WorkCompPolicyAddRs
        insurance_svc_rs = data.get("InsuranceSvcRs", [])
        if insurance_svc_rs and len(insurance_svc_rs) > 0:
            svc_rs = insurance_svc_rs[0]

            # Check for BOP issuance response
            bop_rs = svc_rs.get("BOPPolicyAddRs", [])
            if bop_rs:
                return cls._parse_issuance_response(bop_rs[0], data)

            # Check for WC issuance response
            wc_rs = svc_rs.get("WorkCompPolicyAddRs", [])
            if wc_rs:
                return cls._parse_issuance_response(wc_rs[0], data)

        # Check for error response at top level
        if "error" in data or "errors" in data:
            return cls._parse_error_response(data, http_status)

        # If we can't parse it, return as unknown success
        return cls(
            status=IssuanceStatus.SUCCESS,
            raw_response=data,
        )

    @classmethod
    def _parse_issuance_response(cls, issuance_data: dict, full_response: dict) -> "IssuanceResponse":
        """Parse an issuance-specific response."""
        # Check MsgStatus for the response status
        msg_status_code = None
        msg_status_desc = None

        msg_status_data = issuance_data.get("MsgStatus", {})
        if msg_status_data:
            if "MsgStatusCd" in msg_status_data:
                msg_status_code = str(msg_status_data["MsgStatusCd"].get("value", ""))
            if "MsgStatusDesc" in msg_status_data:
                msg_status_desc = str(msg_status_data["MsgStatusDesc"].get("value", ""))

        # Determine the status
        issuance_status = cls._determine_status(msg_status_code)

        # Parse policy information
        policy_number = None
        quote_number = None
        effective_date = None
        expiration_date = None
        policy_status = None
        total_premium = None

        comml_policy = issuance_data.get("CommlPolicy", {})
        if comml_policy:
            if "PolicyNumber" in comml_policy:
                policy_number = str(comml_policy["PolicyNumber"].get("value", ""))
            if "QuoteNumber" in comml_policy:
                quote_number = str(comml_policy["QuoteNumber"].get("value", ""))
            if "PolicyStatusCd" in comml_policy:
                policy_status = str(comml_policy["PolicyStatusCd"].get("value", ""))

            contract_term = comml_policy.get("ContractTerm", {})
            if contract_term:
                if "EffectiveDt" in contract_term:
                    effective_date = str(contract_term["EffectiveDt"].get("value", ""))
                if "ExpirationDt" in contract_term:
                    expiration_date = str(contract_term["ExpirationDt"].get("value", ""))

            # Get total premium
            if "TotalPremiumAmt" in comml_policy:
                amt = comml_policy["TotalPremiumAmt"].get("Amt", {})
                if amt:
                    total_premium = float(amt.get("value", 0))

        return cls(
            status=issuance_status,
            raw_response=full_response,
            policy_number=policy_number,
            quote_number=quote_number,
            effective_date=effective_date,
            expiration_date=expiration_date,
            policy_status=policy_status,
            total_premium=total_premium,
            message_status_code=msg_status_code,
            message_status_desc=msg_status_desc,
        )

    @classmethod
    def _determine_status(cls, status_code: Optional[str]) -> IssuanceStatus:
        """Determine the issuance status from response indicators."""
        if status_code:
            status_lower = status_code.lower()
            if status_lower in ("success", "complete", "0", "issued"):
                return IssuanceStatus.SUCCESS
            elif status_lower in ("pending", "processing"):
                return IssuanceStatus.PENDING
            elif status_lower in ("error", "failure", "failed", "reject", "rejected"):
                return IssuanceStatus.ERROR

        # Default to success if we got this far
        return IssuanceStatus.SUCCESS

    @classmethod
    def _parse_error_response(cls, data: dict, http_status: int) -> "IssuanceResponse":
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
                    IssuanceValidationError(
                        field=err.get("field"),
                        message=err.get("message") or err.get("description"),
                        code=err.get("code") or err.get("errorCode"),
                    )
                )
            elif isinstance(err, str):
                validation_errors.append(IssuanceValidationError(message=err))

        # If no specific error, use HTTP status
        if not error_message and not validation_errors:
            error_message = f"HTTP {http_status} error"

        return cls(
            status=IssuanceStatus.ERROR,
            raw_response=data,
            error_message=error_message,
            error_code=error_code,
            validation_errors=validation_errors,
        )
