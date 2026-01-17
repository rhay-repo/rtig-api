"""Builder for BOP (Business Owner Policy) quote requests."""

from dataclasses import dataclass, field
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
    OtherOrPriorPolicy,
    LengthTimeInBusiness,
    CommlPolicySupplement,
    CommlPolicy,
    Location,
    QuestionAnswer,
)
from cna_client.models.bop import (
    CommlCoverage,
    ItemValueAmt,
    CommlPropertyInfo,
    PropertyInfo,
    GeneralLiabilityClassification,
    LiabilityInfo,
    BOPLineBusiness,
    Construction,
    BldgImprovements,
    BldgProtection,
    BldgOccupancy,
    CommlSubLocation,
)
from cna_client.models.quote import (
    SignonRq,
    BOPPolicyQuoteInqRq,
    InsuranceSvcRq,
    QuoteRequest,
)


@dataclass
class LocationData:
    """Data for a single location."""
    id: str
    street: str
    city: str
    state: str
    postal_code: str
    street2: Optional[str] = None
    # Building details
    construction_code: str = "JM"
    year_built: int = 2000
    square_feet: int = 5000
    num_stories: int = 1
    num_basements: int = 0
    finished_basement_sqft: int = 0
    unfinished_basement_sqft: int = 0
    # Improvement years
    heating_year: Optional[int] = None
    plumbing_year: Optional[int] = None
    roofing_year: Optional[int] = None
    wiring_year: Optional[int] = None
    # Protection
    distance_to_fire_station_miles: int = 5
    distance_to_hydrant_feet: int = 1000
    # Occupancy
    occupancy_type: str = "b"
    occupancy_code: str = "OF1"
    # Property coverages
    total_insured_value: int = 500000
    bpp_limit: int = 50000
    building_limit: int = 0
    building_deductible: int = 1000
    wind_hail_deductible: int = 0
    glass_deductible: str = "Policy Level"
    # Liability classification
    gl_class_code: Optional[str] = None
    gl_class_desc: Optional[str] = None
    gl_exposure: int = 0
    gl_premium_basis: str = "GrSales"


class BOPQuoteRequestBuilder:
    """
    Builder for BOP (Business Owner Policy) quote requests.

    Provides a fluent API for constructing complex BOP quote requests.

    Example:
        >>> builder = BOPQuoteRequestBuilder()
        >>> request = (
        ...     builder
        ...     .set_client_info("MYLOGIN", "My Agency", "QuoteApp")
        ...     .set_producer("010", "123456")
        ...     .set_business_info(
        ...         name="Pet Supply Store",
        ...         fein="123456789",
        ...         legal_entity="CP",
        ...         sic_code="56990_53",
        ...         full_time_employees=3,
        ...         part_time_employees=2,
        ...     )
        ...     .set_mailing_address("123 Main St", "Chicago", "IL", "60601")
        ...     .set_policy_term(date(2024, 1, 1), date(2025, 1, 1))
        ...     .set_years_in_business(5)
        ...     .add_location(
        ...         location_id="L1",
        ...         street="123 Main St",
        ...         city="Chicago",
        ...         state="IL",
        ...         postal_code="60601",
        ...         construction_code="JM",
        ...         year_built=2010,
        ...         square_feet=5000,
        ...         bpp_limit=100000,
        ...         gl_class_code="56319E",
        ...         gl_class_desc="Retail Stores",
        ...         gl_exposure=500000,
        ...     )
        ...     .set_liability_limits(general_aggregate=2000000, per_occurrence=1000000)
        ...     .add_question_answer("UWSTMT", "YES")
        ...     .build()
        ... )
    """

    def __init__(self):
        """Initialize the builder with empty data."""
        self._login_id: str = "API"
        self._org: str = "CNA"
        self._app_name: str = "API Client"
        self._app_version: str = "1"

        self._branch_code: str = "010"
        self._contract_number: str = "000000"

        self._business_name: Optional[str] = None
        self._legal_entity: str = "CP"
        self._fein: Optional[str] = None
        self._sic_code: Optional[str] = None
        self._full_time_employees: int = 0
        self._part_time_employees: int = 0

        self._mailing_address: Optional[Address] = None
        self._phone: Optional[str] = None

        self._effective_date: Optional[date] = None
        self._expiration_date: Optional[date] = None
        self._controlling_state: Optional[str] = None
        self._num_losses: int = 0
        self._prior_insurer: str = "Unknown"
        self._years_in_business: int = 1

        self._locations: list[LocationData] = []

        self._general_aggregate_limit: int = 2000000
        self._per_occurrence_limit: int = 1000000

        self._question_answers: list[tuple[str, str]] = []

    def set_client_info(
        self,
        login_id: str,
        org: str = "CNA",
        app_name: str = "API Client",
        version: str = "1",
    ) -> "BOPQuoteRequestBuilder":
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
    ) -> "BOPQuoteRequestBuilder":
        """Set producer/agent information."""
        self._branch_code = branch_code
        self._contract_number = contract_number
        return self

    def set_business_info(
        self,
        name: str,
        fein: str,
        sic_code: str,
        legal_entity: str = "CP",
        full_time_employees: int = 0,
        part_time_employees: int = 0,
    ) -> "BOPQuoteRequestBuilder":
        """
        Set business identification information.

        Args:
            name: Business name
            fein: Federal Employer ID Number (9 digits, no dashes)
            sic_code: SIC classification code (e.g., "56990_53")
            legal_entity: Legal entity code (CP=Corp, LL=LLC, IN=Individual, etc.)
            full_time_employees: Number of full-time employees
            part_time_employees: Number of part-time employees
        """
        self._business_name = name
        self._fein = fein
        self._sic_code = sic_code
        self._legal_entity = legal_entity
        self._full_time_employees = full_time_employees
        self._part_time_employees = part_time_employees
        return self

    def set_mailing_address(
        self,
        street: str,
        city: str,
        state: str,
        postal_code: str,
        street2: Optional[str] = None,
        phone: Optional[str] = None,
    ) -> "BOPQuoteRequestBuilder":
        """Set the business mailing address."""
        self._mailing_address = Address.create(
            street=street,
            city=city,
            state=state,
            postal_code=postal_code,
            street2=street2,
        )
        self._phone = phone
        # Set controlling state from mailing address if not set
        if self._controlling_state is None:
            self._controlling_state = state
        return self

    def set_policy_term(
        self,
        effective_date: date,
        expiration_date: date,
    ) -> "BOPQuoteRequestBuilder":
        """Set policy effective and expiration dates."""
        self._effective_date = effective_date
        self._expiration_date = expiration_date
        return self

    def set_loss_history(
        self,
        num_losses: int = 0,
        prior_insurer: str = "Unknown",
    ) -> "BOPQuoteRequestBuilder":
        """Set loss history information."""
        self._num_losses = num_losses
        self._prior_insurer = prior_insurer
        return self

    def set_years_in_business(self, years: int) -> "BOPQuoteRequestBuilder":
        """Set how many years the business has been operating."""
        self._years_in_business = years
        return self

    def set_controlling_state(self, state: str) -> "BOPQuoteRequestBuilder":
        """Set the controlling state for the policy."""
        self._controlling_state = state
        return self

    def add_location(
        self,
        location_id: str,
        street: str,
        city: str,
        state: str,
        postal_code: str,
        street2: Optional[str] = None,
        # Building details
        construction_code: str = "JM",
        year_built: int = 2000,
        square_feet: int = 5000,
        num_stories: int = 1,
        num_basements: int = 0,
        finished_basement_sqft: int = 0,
        unfinished_basement_sqft: int = 0,
        # Improvement years (defaults to year_built if not specified)
        heating_year: Optional[int] = None,
        plumbing_year: Optional[int] = None,
        roofing_year: Optional[int] = None,
        wiring_year: Optional[int] = None,
        # Protection
        distance_to_fire_station_miles: int = 5,
        distance_to_hydrant_feet: int = 1000,
        # Occupancy
        occupancy_type: str = "b",
        occupancy_code: str = "OF1",
        # Property coverages
        total_insured_value: int = 500000,
        bpp_limit: int = 50000,
        building_limit: int = 0,
        building_deductible: int = 1000,
        wind_hail_deductible: int = 0,
        glass_deductible: str = "Policy Level",
        # GL classification
        gl_class_code: Optional[str] = None,
        gl_class_desc: Optional[str] = None,
        gl_exposure: int = 0,
        gl_premium_basis: str = "GrSales",
    ) -> "BOPQuoteRequestBuilder":
        """
        Add a location with building and coverage details.

        Args:
            location_id: Unique location ID (e.g., "L1", "L2")
            street: Street address
            city: City
            state: State code
            postal_code: ZIP code
            construction_code: Construction type (F, JM, NC, MNC, FR)
            year_built: Year building was constructed
            square_feet: Building area
            gl_class_code: GL class code for liability rating
            gl_class_desc: GL class description
            gl_exposure: Exposure amount (gross sales, area, etc.)
        """
        location = LocationData(
            id=location_id,
            street=street,
            city=city,
            state=state,
            postal_code=postal_code,
            street2=street2,
            construction_code=construction_code,
            year_built=year_built,
            square_feet=square_feet,
            num_stories=num_stories,
            num_basements=num_basements,
            finished_basement_sqft=finished_basement_sqft,
            unfinished_basement_sqft=unfinished_basement_sqft,
            heating_year=heating_year or year_built,
            plumbing_year=plumbing_year or year_built,
            roofing_year=roofing_year or year_built,
            wiring_year=wiring_year or year_built,
            distance_to_fire_station_miles=distance_to_fire_station_miles,
            distance_to_hydrant_feet=distance_to_hydrant_feet,
            occupancy_type=occupancy_type,
            occupancy_code=occupancy_code,
            total_insured_value=total_insured_value,
            bpp_limit=bpp_limit,
            building_limit=building_limit,
            building_deductible=building_deductible,
            wind_hail_deductible=wind_hail_deductible,
            glass_deductible=glass_deductible,
            gl_class_code=gl_class_code,
            gl_class_desc=gl_class_desc,
            gl_exposure=gl_exposure,
            gl_premium_basis=gl_premium_basis,
        )
        self._locations.append(location)
        return self

    def set_liability_limits(
        self,
        general_aggregate: int = 2000000,
        per_occurrence: int = 1000000,
    ) -> "BOPQuoteRequestBuilder":
        """Set liability coverage limits."""
        self._general_aggregate_limit = general_aggregate
        self._per_occurrence_limit = per_occurrence
        return self

    def add_question_answer(
        self,
        question_code: str,
        answer: str,
    ) -> "BOPQuoteRequestBuilder":
        """
        Add an underwriting question answer.

        Args:
            question_code: Question code (e.g., "UWSTMT")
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
                        )
                    ],
                    Addr=[self._mailing_address] if self._mailing_address else None,
                    communications=communications,
                ),
                insured_or_principal_info=InsuredOrPrincipalInfo(
                    InsuredOrPrincipalRoleCd=[ValueWrapper(value="Insured")],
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
            contract_term = ContractTerm.create(
                self._effective_date,
                self._expiration_date,
            )

        return CommlPolicy(
            LOBCd=ValueWrapper(value="BOP"),
            ControllingStateProvCd=ValueWrapper(value=self._controlling_state),
            contract_term=contract_term,
            NumLosses=ValueWrapper(value=self._num_losses),
            other_or_prior_policy=[
                OtherOrPriorPolicy(InsurerName=ValueWrapper(value=self._prior_insurer))
            ],
            comml_policy_supplement=CommlPolicySupplement(
                length_time_in_business=LengthTimeInBusiness(
                    NumUnits=ValueWrapper(value=self._years_in_business),
                    UnitMeasurementCd=ValueWrapper(value="ANN"),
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

    def _build_bop_line(self) -> BOPLineBusiness:
        """Build BOP line of business."""
        # Build property info for each location
        property_infos = []
        gl_classifications = []

        for loc in self._locations:
            coverages = [
                CommlCoverage.create("BPP", limit=loc.bpp_limit),
            ]
            if loc.building_limit > 0:
                coverages.append(
                    CommlCoverage.create(
                        "BLDG",
                        limit=loc.building_limit,
                        deductible=loc.building_deductible,
                    )
                )
            coverages.append(
                CommlCoverage.create("WH", deductible=loc.wind_hail_deductible)
            )
            coverages.append(
                CommlCoverage.create("GLASS", deductible_text=loc.glass_deductible)
            )

            property_infos.append(
                CommlPropertyInfo(
                    item_value_amt=ItemValueAmt(
                        Amt=ValueWrapper(value=loc.total_insured_value)
                    ),
                    comml_coverage=coverages,
                    LocationRef=loc.id,
                )
            )

            if loc.gl_class_code:
                gl_classifications.append(
                    GeneralLiabilityClassification.create(
                        class_code=loc.gl_class_code,
                        description=loc.gl_class_desc or "",
                        exposure=loc.gl_exposure,
                        premium_basis=loc.gl_premium_basis,
                        location_ref=loc.id,
                    )
                )

        # Build liability coverages
        liability_coverages = [
            CommlCoverage.create(
                "GENAG",
                limit=self._general_aggregate_limit,
                limit_applies_to="Aggregate",
            ),
            CommlCoverage.create(
                "EAOCC",
                limit=self._per_occurrence_limit,
                limit_applies_to="PerOcc",
            ),
        ]

        # Build question answers
        qa_list = [
            QuestionAnswer.create(code, answer)
            for code, answer in self._question_answers
        ]

        return BOPLineBusiness(
            LOBCd=ValueWrapper(value="BOP"),
            property_info=PropertyInfo(comml_property_info=property_infos),
            liability_info=LiabilityInfo(
                comml_coverage=liability_coverages,
                general_liability_classification=gl_classifications if gl_classifications else None,
            ),
            com_cna_QuestionAnswer=qa_list if qa_list else None,
        )

    def _build_sub_locations(self) -> list[CommlSubLocation]:
        """Build commercial sub-locations with building details."""
        return [
            CommlSubLocation(
                construction=Construction.create(
                    construction_code=loc.construction_code,
                    year_built=loc.year_built,
                    square_feet=loc.square_feet,
                    num_stories=loc.num_stories,
                    num_basements=loc.num_basements,
                    finished_basement_sqft=loc.finished_basement_sqft,
                    unfinished_basement_sqft=loc.unfinished_basement_sqft,
                ),
                bldg_improvements=BldgImprovements.create(
                    heating_year=loc.heating_year or loc.year_built,
                    plumbing_year=loc.plumbing_year or loc.year_built,
                    roofing_year=loc.roofing_year or loc.year_built,
                    wiring_year=loc.wiring_year or loc.year_built,
                ),
                bldg_protection=BldgProtection.create(
                    distance_to_fire_station_miles=loc.distance_to_fire_station_miles,
                    distance_to_hydrant_feet=loc.distance_to_hydrant_feet,
                ),
                bldg_occupancy=[
                    BldgOccupancy.create(
                        occupancy_type=loc.occupancy_type,
                        occupancy_code=loc.occupancy_code,
                    )
                ],
                LocationRef=loc.id,
            )
            for loc in self._locations
        ]

    def build(self) -> QuoteRequest:
        """
        Build the complete BOP quote request.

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

        bop_request = BOPPolicyQuoteInqRq(
            producer=self._build_producer(),
            insured_or_principal=self._build_insured(),
            comml_policy=self._build_policy(),
            location=self._build_locations(),
            bop_line_business=self._build_bop_line(),
            comml_sub_location=self._build_sub_locations(),
        )

        return QuoteRequest(
            signon_rq=SignonRq.create(
                login_id=self._login_id,
                org=self._org,
                app_name=self._app_name,
                version=self._app_version,
            ),
            insurance_svc_rq=[
                InsuranceSvcRq(bop_policy_quote_inq_rq=[bop_request])
            ],
        )
