"""Pydantic models for BOP (Business Owner Policy) quote requests."""

from typing import Optional
from pydantic import BaseModel, Field

from cna_client.models.common import (
    ValueWrapper,
    NumUnitsWrapper,
    QuestionAnswer,
)


class CoverageLimit(BaseModel):
    """Coverage limit specification."""
    FormatInteger: Optional[ValueWrapper] = None
    FormatText: Optional[ValueWrapper] = None
    LimitAppliesToCd: Optional[list[ValueWrapper]] = None


class CoverageDeductible(BaseModel):
    """Coverage deductible specification."""
    FormatInteger: Optional[ValueWrapper] = None
    FormatText: Optional[ValueWrapper] = None


class CommlCoverage(BaseModel):
    """Commercial coverage with limits and deductibles."""
    CoverageCd: Optional[ValueWrapper] = None
    Limit: Optional[list[CoverageLimit]] = None
    Deductible: Optional[list[CoverageDeductible]] = None

    @classmethod
    def create(
        cls,
        coverage_code: str,
        limit: Optional[int] = None,
        deductible: Optional[int] = None,
        limit_applies_to: Optional[str] = None,
        deductible_text: Optional[str] = None,
    ) -> "CommlCoverage":
        """
        Create a coverage specification.

        Args:
            coverage_code: Coverage code (BPP, BLDG, GENAG, EAOCC, etc.)
            limit: Coverage limit amount
            deductible: Deductible amount (integer)
            limit_applies_to: Limit application (Aggregate, PerOcc, etc.)
            deductible_text: Deductible text (e.g., "Policy Level")
        """
        cov = cls(CoverageCd=ValueWrapper(value=coverage_code))

        if limit is not None:
            limit_obj = CoverageLimit(FormatInteger=ValueWrapper(value=limit))
            if limit_applies_to:
                limit_obj.LimitAppliesToCd = [ValueWrapper(value=limit_applies_to)]
            cov.Limit = [limit_obj]

        if deductible is not None:
            cov.Deductible = [CoverageDeductible(FormatInteger=ValueWrapper(value=deductible))]
        elif deductible_text:
            cov.Deductible = [CoverageDeductible(FormatText=ValueWrapper(value=deductible_text))]

        return cov


class ItemValueAmt(BaseModel):
    """Item value amount wrapper."""
    Amt: Optional[ValueWrapper] = None


class CommlPropertyInfo(BaseModel):
    """Commercial property information for a location."""
    item_value_amt: Optional[ItemValueAmt] = Field(default=None, alias="ItemValueAmt")
    comml_coverage: Optional[list[CommlCoverage]] = Field(default=None, alias="CommlCoverage")
    LocationRef: Optional[str] = None

    model_config = {"populate_by_name": True}


class PropertyInfo(BaseModel):
    """Property coverage information."""
    comml_property_info: Optional[list[CommlPropertyInfo]] = Field(default=None, alias="CommlPropertyInfo")

    model_config = {"populate_by_name": True}


class GeneralLiabilityClassification(BaseModel):
    """GL classification for liability rating."""
    ClassCd: Optional[ValueWrapper] = None
    ClassCdDesc: Optional[ValueWrapper] = None
    Exposure: Optional[ValueWrapper] = None
    AlternativeExposure: Optional[ValueWrapper] = None
    PremiumBasisCd: Optional[ValueWrapper] = None
    LocationRef: Optional[str] = None

    @classmethod
    def create(
        cls,
        class_code: str,
        description: str,
        exposure: int,
        premium_basis: str = "GrSales",
        location_ref: str = "L1",
        alt_exposure: int = 0,
    ) -> "GeneralLiabilityClassification":
        """
        Create a GL classification.

        Args:
            class_code: GL class code (e.g., "56319E")
            description: Class description
            exposure: Exposure amount (e.g., gross sales)
            premium_basis: Premium basis code (GrSales, Area, etc.)
            location_ref: Reference to location ID
            alt_exposure: Alternative exposure amount
        """
        return cls(
            ClassCd=ValueWrapper(value=class_code),
            ClassCdDesc=ValueWrapper(value=description),
            Exposure=ValueWrapper(value=exposure),
            AlternativeExposure=ValueWrapper(value=alt_exposure),
            PremiumBasisCd=ValueWrapper(value=premium_basis),
            LocationRef=location_ref,
        )


class LiabilityInfo(BaseModel):
    """Liability coverage information."""
    comml_coverage: Optional[list[CommlCoverage]] = Field(default=None, alias="CommlCoverage")
    general_liability_classification: Optional[list[GeneralLiabilityClassification]] = Field(default=None, alias="GeneralLiabilityClassification")

    model_config = {"populate_by_name": True}


class BOPLineBusiness(BaseModel):
    """BOP line of business details."""
    LOBCd: Optional[ValueWrapper] = None
    property_info: Optional[PropertyInfo] = Field(default=None, alias="PropertyInfo")
    liability_info: Optional[LiabilityInfo] = Field(default=None, alias="LiabilityInfo")
    com_cna_QuestionAnswer: Optional[list[QuestionAnswer]] = Field(
        default=None, alias="com.cna_QuestionAnswer"
    )

    model_config = {"populate_by_name": True}


class BldgArea(BaseModel):
    """Building area specification."""
    NumUnits: Optional[ValueWrapper] = None


class Construction(BaseModel):
    """Building construction details."""
    ConstructionCd: Optional[list[ValueWrapper]] = None
    YearBuilt: Optional[ValueWrapper] = None
    bldg_area: Optional[BldgArea] = Field(default=None, alias="BldgArea")
    NumStories: Optional[ValueWrapper] = None
    NumBasements: Optional[ValueWrapper] = None
    com_cna_UnFinishedBasementArea: Optional[NumUnitsWrapper] = Field(
        default=None, alias="com.cna_UnFinishedBasementArea"
    )
    com_cna_FinishedBasementArea: Optional[NumUnitsWrapper] = Field(
        default=None, alias="com.cna_FinishedBasementArea"
    )

    model_config = {"populate_by_name": True}

    @classmethod
    def create(
        cls,
        construction_code: str,
        year_built: int,
        square_feet: int,
        num_stories: int = 1,
        num_basements: int = 0,
        finished_basement_sqft: int = 0,
        unfinished_basement_sqft: int = 0,
    ) -> "Construction":
        """
        Create construction details.

        Args:
            construction_code: Construction type (F, JM, NC, MNC, FR)
            year_built: Year the building was built
            square_feet: Building area in square feet
            num_stories: Number of stories
            num_basements: Number of basements (0 or 1)
            finished_basement_sqft: Finished basement area
            unfinished_basement_sqft: Unfinished basement area
        """
        return cls(
            ConstructionCd=[ValueWrapper(value=construction_code)],
            YearBuilt=ValueWrapper(value=str(year_built)),
            bldg_area=BldgArea(NumUnits=ValueWrapper(value=square_feet)),
            NumStories=ValueWrapper(value=num_stories),
            NumBasements=ValueWrapper(value=num_basements),
            com_cna_FinishedBasementArea=NumUnitsWrapper(
                NumUnits=ValueWrapper(value=finished_basement_sqft)
            ),
            com_cna_UnFinishedBasementArea=NumUnitsWrapper(
                NumUnits=ValueWrapper(value=unfinished_basement_sqft)
            ),
        )


class BldgImprovements(BaseModel):
    """Building improvement years."""
    HeatingImprovementYear: Optional[ValueWrapper] = None
    PlumbingImprovementYear: Optional[ValueWrapper] = None
    RoofingImprovementYear: Optional[ValueWrapper] = None
    WiringImprovementYear: Optional[ValueWrapper] = None

    @classmethod
    def create(
        cls,
        heating_year: int,
        plumbing_year: int,
        roofing_year: int,
        wiring_year: int,
    ) -> "BldgImprovements":
        return cls(
            HeatingImprovementYear=ValueWrapper(value=str(heating_year)),
            PlumbingImprovementYear=ValueWrapper(value=str(plumbing_year)),
            RoofingImprovementYear=ValueWrapper(value=str(roofing_year)),
            WiringImprovementYear=ValueWrapper(value=str(wiring_year)),
        )


class BldgProtection(BaseModel):
    """Building protection details."""
    DistanceToFireStation: Optional[NumUnitsWrapper] = None
    DistanceToHydrant: Optional[NumUnitsWrapper] = None

    @classmethod
    def create(
        cls,
        distance_to_fire_station_miles: int,
        distance_to_hydrant_feet: int,
    ) -> "BldgProtection":
        return cls(
            DistanceToFireStation=NumUnitsWrapper(
                NumUnits=ValueWrapper(value=distance_to_fire_station_miles)
            ),
            DistanceToHydrant=NumUnitsWrapper(
                NumUnits=ValueWrapper(value=distance_to_hydrant_feet)
            ),
        )


class BldgOccupancy(BaseModel):
    """Building occupancy information."""
    com_cna_OccupancyTypeCd: Optional[ValueWrapper] = Field(
        default=None, alias="com.cna_OccupancyTypeCd"
    )
    com_cna_OccupancyCd: Optional[list[ValueWrapper]] = Field(
        default=None, alias="com.cna_OccupancyCd"
    )

    model_config = {"populate_by_name": True}

    @classmethod
    def create(cls, occupancy_type: str = "b", occupancy_code: str = "OF1") -> "BldgOccupancy":
        """
        Create occupancy info.

        Args:
            occupancy_type: Occupancy type (a=owner, b=tenant, etc.)
            occupancy_code: Occupancy code
        """
        return cls(
            com_cna_OccupancyTypeCd=ValueWrapper(value=occupancy_type),
            com_cna_OccupancyCd=[ValueWrapper(value=occupancy_code)],
        )


class CommlSubLocation(BaseModel):
    """Commercial sub-location with building details."""
    construction: Optional[Construction] = Field(default=None, alias="Construction")
    bldg_improvements: Optional[BldgImprovements] = Field(default=None, alias="BldgImprovements")
    bldg_protection: Optional[BldgProtection] = Field(default=None, alias="BldgProtection")
    bldg_occupancy: Optional[list[BldgOccupancy]] = Field(default=None, alias="BldgOccupancy")
    LocationRef: Optional[str] = None

    model_config = {"populate_by_name": True}
