"""Quote request envelope models."""

from typing import Optional
from pydantic import BaseModel, Field

from cna_client.models.common import (
    ValueWrapper,
    Producer,
    InsuredOrPrincipal,
    CommlPolicy,
    Location,
)
from cna_client.models.bop import BOPLineBusiness, CommlSubLocation
from cna_client.models.wc import WorkCompLineBusiness


class CustId(BaseModel):
    """Customer identification."""
    CustLoginId: Optional[str] = None


class SignonPswd(BaseModel):
    """Signon password container."""
    cust_id: Optional[CustId] = Field(default=None, alias="CustId")

    model_config = {"populate_by_name": True}


class ClientApp(BaseModel):
    """Client application identification."""
    Org: Optional[str] = None
    Name: Optional[str] = None
    Version: Optional[str] = None


class SignonRq(BaseModel):
    """Signon request header."""
    signon_pswd: Optional[SignonPswd] = Field(default=None, alias="SignonPswd")
    client_app: Optional[ClientApp] = Field(default=None, alias="ClientApp")

    model_config = {"populate_by_name": True}

    @classmethod
    def create(
        cls,
        login_id: str,
        org: str = "CNA",
        app_name: str = "API Client",
        version: str = "1",
    ) -> "SignonRq":
        return cls(
            signon_pswd=SignonPswd(cust_id=CustId(CustLoginId=login_id)),
            client_app=ClientApp(Org=org, Name=app_name, Version=version),
        )


class BOPPolicyQuoteInqRq(BaseModel):
    """BOP policy quote inquiry request."""
    producer: Optional[list[Producer]] = Field(default=None, alias="Producer")
    insured_or_principal: Optional[list[InsuredOrPrincipal]] = Field(default=None, alias="InsuredOrPrincipal")
    comml_policy: Optional[CommlPolicy] = Field(default=None, alias="CommlPolicy")
    location: Optional[list[Location]] = Field(default=None, alias="Location")
    bop_line_business: Optional[BOPLineBusiness] = Field(default=None, alias="BOPLineBusiness")
    comml_sub_location: Optional[list[CommlSubLocation]] = Field(default=None, alias="CommlSubLocation")

    model_config = {"populate_by_name": True}


class WorkCompPolicyQuoteInqRq(BaseModel):
    """Workers Comp policy quote inquiry request."""
    producer: Optional[list[Producer]] = Field(default=None, alias="Producer")
    insured_or_principal: Optional[list[InsuredOrPrincipal]] = Field(default=None, alias="InsuredOrPrincipal")
    comml_policy: Optional[CommlPolicy] = Field(default=None, alias="CommlPolicy")
    location: Optional[list[Location]] = Field(default=None, alias="Location")
    work_comp_line_business: Optional[WorkCompLineBusiness] = Field(default=None, alias="WorkCompLineBusiness")

    model_config = {"populate_by_name": True}


class BOPPolicyAddRq(BaseModel):
    """BOP policy add/issue request."""
    producer: Optional[list[Producer]] = Field(default=None, alias="Producer")
    insured_or_principal: Optional[list[InsuredOrPrincipal]] = Field(default=None, alias="InsuredOrPrincipal")
    comml_policy: Optional[CommlPolicy] = Field(default=None, alias="CommlPolicy")
    location: Optional[list[Location]] = Field(default=None, alias="Location")
    bop_line_business: Optional[BOPLineBusiness] = Field(default=None, alias="BOPLineBusiness")
    comml_sub_location: Optional[list[CommlSubLocation]] = Field(default=None, alias="CommlSubLocation")

    model_config = {"populate_by_name": True}


class WorkCompPolicyAddRq(BaseModel):
    """Workers Comp policy add/issue request."""
    producer: Optional[list[Producer]] = Field(default=None, alias="Producer")
    insured_or_principal: Optional[list[InsuredOrPrincipal]] = Field(default=None, alias="InsuredOrPrincipal")
    comml_policy: Optional[CommlPolicy] = Field(default=None, alias="CommlPolicy")
    location: Optional[list[Location]] = Field(default=None, alias="Location")
    work_comp_line_business: Optional[WorkCompLineBusiness] = Field(default=None, alias="WorkCompLineBusiness")

    model_config = {"populate_by_name": True}


class InsuranceSvcRq(BaseModel):
    """Insurance service request container."""
    bop_policy_quote_inq_rq: Optional[list[BOPPolicyQuoteInqRq]] = Field(default=None, alias="BOPPolicyQuoteInqRq")
    work_comp_policy_quote_inq_rq: Optional[list[WorkCompPolicyQuoteInqRq]] = Field(default=None, alias="WorkCompPolicyQuoteInqRq")
    bop_policy_add_rq: Optional[list[BOPPolicyAddRq]] = Field(default=None, alias="BOPPolicyAddRq")
    work_comp_policy_add_rq: Optional[list[WorkCompPolicyAddRq]] = Field(default=None, alias="WorkCompPolicyAddRq")

    model_config = {"populate_by_name": True}


class QuoteRequest(BaseModel):
    """
    Base quote request envelope.

    This is the top-level structure for all quote submissions to CNA.
    """
    signon_rq: Optional[SignonRq] = Field(default=None, alias="SignonRq")
    insurance_svc_rq: Optional[list[InsuranceSvcRq]] = Field(default=None, alias="InsuranceSvcRq")

    model_config = {"populate_by_name": True}

    def to_api_dict(self) -> dict:
        """
        Convert to dictionary for API submission.

        Uses by_alias=True to ensure field names like 'com.cna_QuestionAnswer'
        are serialized correctly.
        """
        return self.model_dump(by_alias=True, exclude_none=True)
