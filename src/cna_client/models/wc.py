"""Pydantic models for WC (Workers Compensation) quote requests."""

from typing import Optional, Union
from pydantic import BaseModel, Field

from cna_client.models.common import (
    ValueWrapper,
    AmountWrapper,
    QuestionAnswer,
)


class WorkCompRateClass(BaseModel):
    """Workers comp rating classification."""
    RatingClassificationCd: Optional[ValueWrapper] = None
    Exposure: Optional[Union[str, int]] = None  # Can be string "0" or int

    @classmethod
    def create(
        cls,
        class_code: str,
        payroll_exposure: int = 0,
    ) -> "WorkCompRateClass":
        """
        Create a WC rate class.

        Args:
            class_code: WC class code (e.g., "8810A")
            payroll_exposure: Annual payroll for this class
        """
        return cls(
            RatingClassificationCd=ValueWrapper(value=class_code),
            Exposure=str(payroll_exposure),
        )


class WorkCompLocInfo(BaseModel):
    """Workers comp location information."""
    work_comp_rate_class: Optional[list[WorkCompRateClass]] = Field(default=None, alias="WorkCompRateClass")
    LocationRef: Optional[str] = None
    NameInfoRef: Optional[str] = None

    model_config = {"populate_by_name": True}


class WorkCompRateState(BaseModel):
    """Workers comp rate state with locations."""
    StateProvCd: Optional[ValueWrapper] = None
    work_comp_loc_info: Optional[list[WorkCompLocInfo]] = Field(default=None, alias="WorkCompLocInfo")

    model_config = {"populate_by_name": True}

    @classmethod
    def create(
        cls,
        state: str,
        locations: list[WorkCompLocInfo],
    ) -> "WorkCompRateState":
        return cls(
            StateProvCd=ValueWrapper(value=state),
            work_comp_loc_info=locations,
        )


class CurrentTermAmt(BaseModel):
    """Current term amount for WC."""
    Amt: Optional[ValueWrapper] = None


class WorkCompLineBusiness(BaseModel):
    """Workers Compensation line of business details."""
    current_term_amt: Optional[CurrentTermAmt] = Field(default=None, alias="CurrentTermAmt")
    work_comp_rate_state: Optional[list[WorkCompRateState]] = Field(default=None, alias="WorkCompRateState")
    com_cna_QuestionAnswer: Optional[list[QuestionAnswer]] = Field(
        default=None, alias="com.cna_QuestionAnswer"
    )

    model_config = {"populate_by_name": True}
