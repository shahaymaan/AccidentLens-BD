from typing import Literal

from pydantic import BaseModel, Field, ConfigDict


# System health response
class HealthResponse(BaseModel):

    status: str
    service: str
    version: str


# Record linkage input features
class LinkageRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        allow_inf_nan=False
    )

    date_difference_days: int | None = Field(
        ..., ge=0
    )

    time_difference_minutes: float | None = Field(
        ..., ge=0
    )

    district_match: Literal[0, 1] | None

    upazila_match: Literal[0, 1] | None

    category_match: Literal[0, 1] | None

    location_similarity: float | None = Field(
        ..., ge=0, le=1
    )

    vehicle_similarity: float | None = Field(
        ..., ge=0, le=1
    )

    fatality_difference: int | None = Field(
        ..., ge=0
    )

    injury_difference: int | None = Field(
        ..., ge=0
    )


# Individual feature explanation
class FeatureContribution(BaseModel):

    feature: str
    transformed_value: float
    coefficient: float
    contribution: float


# Record linkage output
class LinkageResponse(BaseModel):

    model_version: str
    matching_score: float = Field(ge=0, le=1)
    threshold: float = Field(ge=0, le=1)
    prediction: Literal[0, 1]
    recommendation: str
    intercept: float
    log_odds: float
    contributions: list[FeatureContribution]
    requires_human_review: bool = True