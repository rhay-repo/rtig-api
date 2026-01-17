"""Common Pydantic models shared across quote requests."""

from datetime import date
from typing import Any, Optional, Union
from pydantic import BaseModel, Field, model_serializer


class ValueWrapper(BaseModel):
    """
    CNA APIs wrap most values in {"value": X} objects.

    This model handles serialization/deserialization of these wrappers.
    """
    value: Union[str, int, float, bool]

    @classmethod
    def wrap(cls, val: Any) -> "ValueWrapper":
        """Create a ValueWrapper from a raw value."""
        return cls(value=val)


class AmountWrapper(BaseModel):
    """Wrapper for monetary amounts."""
    Amt: ValueWrapper

    @classmethod
    def wrap(cls, amount: Union[int, float]) -> "AmountWrapper":
        return cls(Amt=ValueWrapper(value=amount))


class NumUnitsWrapper(BaseModel):
    """Wrapper for numeric units (area, distance, time periods)."""
    NumUnits: ValueWrapper
    UnitMeasurementCd: Optional[ValueWrapper] = None

    @classmethod
    def wrap(cls, num: int, unit: Optional[str] = None) -> "NumUnitsWrapper":
        result = cls(NumUnits=ValueWrapper(value=num))
        if unit:
            result.UnitMeasurementCd = ValueWrapper(value=unit)
        return result


class Address(BaseModel):
    """Physical or mailing address."""
    AddrTypeCd: Optional[list[ValueWrapper]] = None
    Addr1: Optional[ValueWrapper] = None
    Addr2: Optional[ValueWrapper] = None
    City: Optional[ValueWrapper] = None
    StateProvCd: Optional[ValueWrapper] = None
    PostalCode: Optional[ValueWrapper] = None

    @classmethod
    def create(
        cls,
        street: str,
        city: str,
        state: str,
        postal_code: str,
        street2: Optional[str] = None,
        addr_type: str = "MailingAddress",
    ) -> "Address":
        """Create an address with standard formatting."""
        addr = cls(
            AddrTypeCd=[ValueWrapper(value=addr_type)],
            Addr1=ValueWrapper(value=street),
            City=ValueWrapper(value=city),
            StateProvCd=ValueWrapper(value=state),
            PostalCode=ValueWrapper(value=postal_code),
        )
        if street2:
            addr.Addr2 = ValueWrapper(value=street2)
        return addr


class PhoneInfo(BaseModel):
    """Phone contact information."""
    PhoneTypeCd: Optional[ValueWrapper] = None
    CommunicationUseCd: Optional[list[ValueWrapper]] = None
    PhoneNumber: Optional[ValueWrapper] = None

    @classmethod
    def create(
        cls,
        number: str,
        phone_type: str = "Phone",
        use: str = "Day",
    ) -> "PhoneInfo":
        return cls(
            PhoneTypeCd=ValueWrapper(value=phone_type),
            CommunicationUseCd=[ValueWrapper(value=use)],
            PhoneNumber=ValueWrapper(value=number),
        )


class Communications(BaseModel):
    """Contact communications (phone, email, etc.)."""
    phone_info: Optional[list[PhoneInfo]] = Field(default=None, alias="PhoneInfo")

    model_config = {"populate_by_name": True}


class TaxIdentity(BaseModel):
    """Tax identification (FEIN, SSN, etc.)."""
    TaxIdTypeCd: Optional[ValueWrapper] = None
    TaxId: Optional[ValueWrapper] = None

    @classmethod
    def fein(cls, tax_id: str) -> "TaxIdentity":
        """Create a Federal Employer ID Number."""
        return cls(
            TaxIdTypeCd=ValueWrapper(value="FEIN"),
            TaxId=ValueWrapper(value=tax_id),
        )


class CommlName(BaseModel):
    """Commercial business name."""
    CommercialName: Optional[ValueWrapper] = None


class NameInfo(BaseModel):
    """Name and identification information."""
    comml_name: Optional[CommlName] = Field(default=None, alias="CommlName")
    LegalEntityCd: Optional[ValueWrapper] = None
    tax_identity: Optional[list[TaxIdentity]] = Field(default=None, alias="TaxIdentity")
    id: Optional[str] = None

    model_config = {"populate_by_name": True}

    @classmethod
    def create(
        cls,
        business_name: str,
        legal_entity: str,
        fein: str,
        name_id: Optional[str] = None,
    ) -> "NameInfo":
        """
        Create name info for a business.

        Args:
            business_name: Commercial business name
            legal_entity: Legal entity code (CP=Corporation, LL=LLC, etc.)
            fein: Federal Employer ID Number
            name_id: Optional reference ID for linking
        """
        return cls(
            comml_name=CommlName(CommercialName=ValueWrapper(value=business_name)),
            LegalEntityCd=ValueWrapper(value=legal_entity),
            tax_identity=[TaxIdentity.fein(fein)],
            id=name_id,
        )


class BusinessInfo(BaseModel):
    """Business classification and employee information."""
    SICCd: Optional[ValueWrapper] = None
    NumEmployeesFullTime: Optional[ValueWrapper] = None
    NumEmployeesPartTime: Optional[ValueWrapper] = None


class InsuredOrPrincipalInfo(BaseModel):
    """Information about the insured entity."""
    InsuredOrPrincipalRoleCd: Optional[list[ValueWrapper]] = None
    business_info: Optional[BusinessInfo] = Field(default=None, alias="BusinessInfo")

    model_config = {"populate_by_name": True}


class GeneralPartyInfo(BaseModel):
    """General party information combining name, address, and communications."""
    name_info: Optional[list[NameInfo]] = Field(default=None, alias="NameInfo")
    Addr: Optional[list[Address]] = None
    communications: Optional[Communications] = Field(default=None, alias="Communications")

    model_config = {"populate_by_name": True}


class InsuredOrPrincipal(BaseModel):
    """Complete insured/principal entity."""
    general_party_info: Optional[GeneralPartyInfo] = Field(default=None, alias="GeneralPartyInfo")
    insured_or_principal_info: Optional[InsuredOrPrincipalInfo] = Field(default=None, alias="InsuredOrPrincipalInfo")

    model_config = {"populate_by_name": True}


class ProducerInfo(BaseModel):
    """Producer/agent information."""
    ContractNumber: Optional[ValueWrapper] = None
    com_cna_branchCode: Optional[list[ValueWrapper]] = Field(
        default=None, alias="com.cna_branchCode"
    )

    model_config = {"populate_by_name": True}


class Producer(BaseModel):
    """Producer entity."""
    producer_info: Optional[ProducerInfo] = Field(default=None, alias="ProducerInfo")

    model_config = {"populate_by_name": True}


class DurationPeriod(BaseModel):
    """Time duration specification."""
    NumUnits: Optional[ValueWrapper] = None
    UnitMeasurementCd: Optional[ValueWrapper] = None


class ContractTerm(BaseModel):
    """Policy contract term dates."""
    EffectiveDt: Optional[ValueWrapper] = None
    ExpirationDt: Optional[ValueWrapper] = None
    duration_period: Optional[DurationPeriod] = Field(default=None, alias="DurationPeriod")

    model_config = {"populate_by_name": True}

    @classmethod
    def create(
        cls,
        effective_date: date,
        expiration_date: date,
        duration_months: int = 12,
    ) -> "ContractTerm":
        return cls(
            EffectiveDt=ValueWrapper(value=effective_date.isoformat()),
            ExpirationDt=ValueWrapper(value=expiration_date.isoformat()),
            duration_period=DurationPeriod(
                NumUnits=ValueWrapper(value=duration_months),
                UnitMeasurementCd=ValueWrapper(value="MON"),
            ),
        )


class OtherOrPriorPolicy(BaseModel):
    """Prior insurance information."""
    InsurerName: Optional[ValueWrapper] = None


class LengthTimeInBusiness(BaseModel):
    """How long the business has been operating."""
    NumUnits: Optional[ValueWrapper] = None
    UnitMeasurementCd: Optional[ValueWrapper] = None


class CommlPolicySupplement(BaseModel):
    """Supplemental policy information."""
    length_time_in_business: Optional[LengthTimeInBusiness] = Field(default=None, alias="LengthTimeInBusiness")

    model_config = {"populate_by_name": True}


class CommlPolicy(BaseModel):
    """Commercial policy details."""
    LOBCd: Optional[ValueWrapper] = None
    ControllingStateProvCd: Optional[ValueWrapper] = None
    contract_term: Optional[ContractTerm] = Field(default=None, alias="ContractTerm")
    NumLosses: Optional[ValueWrapper] = None
    other_or_prior_policy: Optional[list[OtherOrPriorPolicy]] = Field(default=None, alias="OtherOrPriorPolicy")
    comml_policy_supplement: Optional[CommlPolicySupplement] = Field(default=None, alias="CommlPolicySupplement")

    model_config = {"populate_by_name": True}


class Location(BaseModel):
    """Physical location for coverage."""
    Addr: Optional[Address] = None
    id: Optional[str] = None


class QuestionAnswer(BaseModel):
    """Underwriting question response."""
    com_cna_QuestionCd: Optional[ValueWrapper] = Field(
        default=None, alias="com.cna_QuestionCd"
    )
    YesNoCd: Optional[ValueWrapper] = None

    model_config = {"populate_by_name": True}

    @classmethod
    def create(cls, question_code: str, answer: str) -> "QuestionAnswer":
        """
        Create a question answer.

        Args:
            question_code: UW question code (e.g., "UWSTMT", "WORK21352")
            answer: "YES" or "NO"
        """
        return cls(
            com_cna_QuestionCd=ValueWrapper(value=question_code),
            YesNoCd=ValueWrapper(value=answer.upper()),
        )
