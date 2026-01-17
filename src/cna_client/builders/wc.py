"""Builder for WC (Workers Compensation) quote requests."""

from dataclasses import dataclass
from datetime import date
from typing import Optional

from cna_client.models.common import (
    ValueWrapper,
    Address,
    PhoneInfo,
    Communications,
    NameInfo,
    BusinessInfo,
    InsuredOrPrincipalInfo,
    GeneralPartyInfo,
    InsuredOrPrincipal,
    ProducerInfo,
    Producer,
    ContractTerm,
    LengthTimeInBusiness,
    CommlPolicySupplement,
    CommlPolicy,
    Location,
    QuestionAnswer,
)
from cna_client.models.wc import (
    WorkCompRateClass,
    WorkCompLocInfo,
    WorkCompRateState,
    CurrentTermAmt,
    WorkCompLineBusiness,
)
from cna_client.models.quote import (
    SignonRq,
    WorkCompPolicyQuoteInqRq,
    InsuranceSvcRq,
    QuoteRequest,
)


@dataclass
class WCLocationData:
    """Data for a WC location."""
    id: str
    name_info_ref: str
    street: str
    city: str
    state: str
    postal_code: str
    street2: Optional[str] = None


@dataclass
class WCClassification:
    """Workers comp classification data."""
    state: str
    class_code: str
    payroll: int
    location_ref: str
    name_info_ref: str


class WCQuoteRequestBuilder:
    """
    Builder for Workers Compensation quote requests.

    Provides a fluent API for constructing complex WC quote requests.

    Example:
        >>> builder = WCQuoteRequestBuilder()
        >>> request = (
        ...     builder
        ...     .set_client_info("MYLOGIN", "My Agency")
        ...     .set_producer("010", "123456")
        ...     .set_business_info(
        ...         name="Construction Company",
        ...         fein="123456789",
        ...         legal_entity="LL",
        ...         sic_code="07821_51",
        ...         full_time_employees=5,
        ...     )
        ...     .set_mailing_address("123 Main St", "Los Angeles", "CA", "90001")
        ...     .set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
        ...     .set_years_in_business(10)
        ...     .add_location("L1", "123 Main St", "Los Angeles", "CA", "90001")
        ...     .add_classification(
        ...         state="CA",
        ...         class_code="8810A",
        ...         payroll=100000,
        ...         location_ref="L1",
        ...     )
        ...     .set_estimated_annual_premium(25000)
        ...     .add_question_answer("UWSTMT", "YES")
        ...     .build()
        ... )
    """

    def __init__(self):
        """Initialize the builder with empty data."""
        self._login_id: str = "API"
        self._org: str = "CNA"
        self._app_name: str = "Full Quote"
        self._app_version: Optional[str] = None

        self._branch_code: str = "010"
        self._contract_number: str = "000000"

        self._business_name: Optional[str] = None
        self._legal_entity: str = "LL"
        self._fein: Optional[str] = None
        self._sic_code: Optional[str] = None
        self._full_time_employees: int = 0
        self._part_time_employees: int = 0
        self._name_info_id: str = "N001"

        self._mailing_address: Optional[Address] = None
        self._phone: Optional[str] = None

        self._effective_date: Optional[date] = None
        self._expiration_date: Optional[date] = None
        self._years_in_business: int = 1

        self._locations: list[WCLocationData] = []
        self._classifications: list[WCClassification] = []

        self._estimated_annual_premium: int = 0

        self._question_answers: list[tuple[str, str]] = []

    def set_client_info(
        self,
        login_id: str,
        org: str = "API",
        app_name: str = "Full Quote",
        version: Optional[str] = None,
    ) -> "WCQuoteRequestBuilder":
        """Set client application identification."""
        self._login_id = login_id
        self._org = org
        self._app_name = app_name
        self._app_version = version
        return self

    def set_producer(
        self,
        branch_code: str,
        contract_number: str = "000000",
    ) -> "WCQuoteRequestBuilder":
        """Set producer/agent information."""
        self._branch_code = branch_code
        self._contract_number = contract_number
        return self

    def set_business_info(
        self,
        name: str,
        fein: str,
        sic_code: str,
        legal_entity: str = "LL",
        full_time_employees: int = 0,
        part_time_employees: int = 0,
        name_info_id: str = "N001",
    ) -> "WCQuoteRequestBuilder":
        """
        Set business identification information.

        Args:
            name: Business name
            fein: Federal Employer ID Number (9 digits, no dashes)
            sic_code: SIC classification code (e.g., "07821_51")
            legal_entity: Legal entity code (CP=Corp, LL=LLC, IN=Individual, etc.)
            full_time_employees: Number of full-time employees
            part_time_employees: Number of part-time employees
            name_info_id: ID for referencing this entity in classifications
        """
        self._business_name = name
        self._fein = fein
        self._sic_code = sic_code
        self._legal_entity = legal_entity
        self._full_time_employees = full_time_employees
        self._part_time_employees = part_time_employees
        self._name_info_id = name_info_id
        return self

    def set_mailing_address(
        self,
        street: str,
        city: str,
        state: str,
        postal_code: str,
        street2: Optional[str] = None,
        phone: Optional[str] = None,
    ) -> "WCQuoteRequestBuilder":
        """Set the business mailing address."""
        self._mailing_address = Address.create(
            street=street,
            city=city,
            state=state,
            postal_code=postal_code,
            street2=street2,
        )
        self._phone = phone
        return self

    def set_policy_term(
        self,
        effective_date: date,
        expiration_date: date,
    ) -> "WCQuoteRequestBuilder":
        """Set policy effective and expiration dates."""
        self._effective_date = effective_date
        self._expiration_date = expiration_date
        return self

    def set_years_in_business(self, years: int) -> "WCQuoteRequestBuilder":
        """Set how many years the business has been operating."""
        self._years_in_business = years
        return self

    def add_location(
        self,
        location_id: str,
        street: str,
        city: str,
        state: str,
        postal_code: str,
        street2: Optional[str] = None,
        name_info_ref: Optional[str] = None,
    ) -> "WCQuoteRequestBuilder":
        """
        Add a work location.

        Args:
            location_id: Unique location ID (e.g., "L1", "L2")
            street: Street address
            city: City
            state: State code
            postal_code: ZIP code
            name_info_ref: Reference to name info ID (defaults to main business)
        """
        location = WCLocationData(
            id=location_id,
            name_info_ref=name_info_ref or self._name_info_id,
            street=street,
            city=city,
            state=state,
            postal_code=postal_code,
            street2=street2,
        )
        self._locations.append(location)
        return self

    def add_classification(
        self,
        state: str,
        class_code: str,
        payroll: int = 0,
        location_ref: str = "L1",
        name_info_ref: Optional[str] = None,
    ) -> "WCQuoteRequestBuilder":
        """
        Add a workers comp classification.

        Args:
            state: State for this classification
            class_code: WC class code (e.g., "8810A")
            payroll: Annual payroll for this classification
            location_ref: Reference to location ID
            name_info_ref: Reference to name info ID
        """
        classification = WCClassification(
            state=state,
            class_code=class_code,
            payroll=payroll,
            location_ref=location_ref,
            name_info_ref=name_info_ref or self._name_info_id,
        )
        self._classifications.append(classification)
        return self

    def set_estimated_annual_premium(self, amount: int) -> "WCQuoteRequestBuilder":
        """Set estimated annual premium (current term amount)."""
        self._estimated_annual_premium = amount
        return self

    def add_question_answer(
        self,
        question_code: str,
        answer: str,
    ) -> "WCQuoteRequestBuilder":
        """
        Add an underwriting question answer.

        Args:
            question_code: Question code (e.g., "UWSTMT", "WORK21352")
            answer: "YES" or "NO"
        """
        self._question_answers.append((question_code, answer))
        return self

    def _build_producer(self) -> list[Producer]:
        """Build producer section."""
        return [
            Producer(
                producer_info=ProducerInfo(
                    ContractNumber=ValueWrapper(value=self._contract_number),
                    com_cna_branchCode=[ValueWrapper(value=self._branch_code)],
                )
            )
        ]

    def _build_insured(self) -> list[InsuredOrPrincipal]:
        """Build insured/principal section."""
        communications = None
        if self._phone:
            communications = Communications(
                phone_info=[PhoneInfo.create(self._phone)]
            )

        return [
            InsuredOrPrincipal(
                general_party_info=GeneralPartyInfo(
                    name_info=[
                        NameInfo.create(
                            business_name=self._business_name,
                            legal_entity=self._legal_entity,
                            fein=self._fein,
                            name_id=self._name_info_id,
                        )
                    ],
                    Addr=[self._mailing_address] if self._mailing_address else None,
                    communications=communications,
                ),
                insured_or_principal_info=InsuredOrPrincipalInfo(
                    business_info=BusinessInfo(
                        SICCd=ValueWrapper(value=self._sic_code),
                        NumEmployeesFullTime=ValueWrapper(value=self._full_time_employees),
                        NumEmployeesPartTime=ValueWrapper(value=self._part_time_employees),
                    ),
                ),
            )
        ]

    def _build_policy(self) -> CommlPolicy:
        """Build commercial policy section."""
        contract_term = None
        if self._effective_date and self._expiration_date:
            contract_term = ContractTerm(
                EffectiveDt=ValueWrapper(value=self._effective_date.isoformat()),
                ExpirationDt=ValueWrapper(value=self._expiration_date.isoformat()),
            )

        return CommlPolicy(
            contract_term=contract_term,
            comml_policy_supplement=CommlPolicySupplement(
                length_time_in_business=LengthTimeInBusiness(
                    NumUnits=ValueWrapper(value=self._years_in_business),
                )
            ),
        )

    def _build_locations(self) -> list[Location]:
        """Build location list."""
        return [
            Location(
                Addr=Address.create(
                    street=loc.street,
                    city=loc.city,
                    state=loc.state,
                    postal_code=loc.postal_code,
                    street2=loc.street2,
                ),
                id=loc.id,
            )
            for loc in self._locations
        ]

    def _build_wc_line(self) -> WorkCompLineBusiness:
        """Build Workers Comp line of business."""
        # Group classifications by state
        state_classifications: dict[str, list[WCClassification]] = {}
        for cls in self._classifications:
            if cls.state not in state_classifications:
                state_classifications[cls.state] = []
            state_classifications[cls.state].append(cls)

        # Build rate states
        rate_states = []
        for state, classifications in state_classifications.items():
            # Group by location
            loc_info_map: dict[str, list[WorkCompRateClass]] = {}
            loc_name_refs: dict[str, str] = {}

            for cls in classifications:
                if cls.location_ref not in loc_info_map:
                    loc_info_map[cls.location_ref] = []
                    loc_name_refs[cls.location_ref] = cls.name_info_ref

                loc_info_map[cls.location_ref].append(
                    WorkCompRateClass.create(cls.class_code, cls.payroll)
                )

            loc_infos = [
                WorkCompLocInfo(
                    work_comp_rate_class=rate_classes,
                    LocationRef=loc_ref,
                    NameInfoRef=loc_name_refs[loc_ref],
                )
                for loc_ref, rate_classes in loc_info_map.items()
            ]

            rate_states.append(
                WorkCompRateState.create(state, loc_infos)
            )

        # Build question answers
        qa_list = [
            QuestionAnswer.create(code, answer)
            for code, answer in self._question_answers
        ]

        return WorkCompLineBusiness(
            current_term_amt=CurrentTermAmt(
                Amt=ValueWrapper(value=self._estimated_annual_premium)
            ) if self._estimated_annual_premium else None,
            work_comp_rate_state=rate_states if rate_states else None,
            com_cna_QuestionAnswer=qa_list if qa_list else None,
        )

    def build(self) -> QuoteRequest:
        """
        Build the complete WC quote request.

        Returns:
            QuoteRequest ready for API submission.

        Raises:
            ValueError: If required fields are missing.
        """
        # Validate required fields
        if not self._business_name:
            raise ValueError("Business name is required")
        if not self._fein:
            raise ValueError("FEIN is required")
        if not self._sic_code:
            raise ValueError("SIC code is required")
        if not self._locations:
            raise ValueError("At least one location is required")
        if not self._effective_date or not self._expiration_date:
            raise ValueError("Policy effective and expiration dates are required")

        wc_request = WorkCompPolicyQuoteInqRq(
            producer=self._build_producer(),
            insured_or_principal=self._build_insured(),
            comml_policy=self._build_policy(),
            location=self._build_locations(),
            work_comp_line_business=self._build_wc_line(),
        )

        client_app_kwargs = {
            "login_id": self._login_id,
            "org": self._org,
            "app_name": self._app_name,
        }
        if self._app_version:
            client_app_kwargs["version"] = self._app_version

        return QuoteRequest(
            signon_rq=SignonRq.create(**client_app_kwargs),
            insurance_svc_rq=[
                InsuranceSvcRq(work_comp_policy_quote_inq_rq=[wc_request])
            ],
        )
