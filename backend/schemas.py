from typing import Literal
from datetime import date

from pydantic import HttpUrl

from pydantic import BaseModel, Field, ConfigDict

from scripts.extract_llm import AccidentMention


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

# Bilingual accident extraction input
class ExtractionRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    article_text: str = Field(
        min_length=1,
        max_length=20000
    )


# Structured accident extraction output
class ExtractionResponse(BaseModel):

    model_name: str

    accident: AccidentMention

    annotation_status: Literal["pending"] = "pending"



# Structured accident comparison input
class ComparisonRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid"
    )

    mention_a: AccidentMention
    mention_b: AccidentMention


# Integrated comparison and prediction output
class ComparisonResponse(BaseModel):

    features: LinkageRequest
    linkage: LinkageResponse


# Discovered accident report metadata
class DiscoveryCandidate(BaseModel):

    source: str
    language: Literal["bn", "en"]
    title: str
    source_url: str
    published_raw: str | None
    discovery_status: Literal["candidate"]


# Individual news source retrieval status
class DiscoverySourceStatus(BaseModel):

    source: str
    status: Literal["success", "failed"]

    feed_format: Literal["RSS", "Atom"] | None = None

    available_articles: int | None = Field(
        default=None,
        ge=0
    )

    candidate_articles: int | None = Field(
        default=None,
        ge=0
    )

    error_type: str | None = None



# Combined news discovery response
class DiscoveryResponse(BaseModel):

    sources: list[DiscoverySourceStatus]

    total_candidates: int = Field(ge=0)

    candidates: list[DiscoveryCandidate]


# Register a source report and extracted accident mention
class RegistrationRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    source: str = Field(
        min_length=1,
        max_length=200
    )

    language: Literal["bn", "en"]

    source_url: HttpUrl

    publication_date: date | None = None

    accident: AccidentMention


# Confirm successful database registration
class RegistrationResponse(BaseModel):

    report_id: str
    mention_id: str

    annotation_status: Literal["pending"] = "pending"

    requires_human_review: bool = True

# Retrieve registered accident information
class RegisteredMention(BaseModel):

    report_id: str
    mention_id: str
    event_id: str | None

    source: str
    language: Literal["bn", "en"]
    source_url: str
    publication_date: str | None
    retrieved_at: str | None

    accident: AccidentMention

    annotation_status: Literal[
        "pending", "reviewed", "uncertain"
    ]

# Researcher-approved consolidated accident information
class EventDetails(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    accident_date: str | None
    accident_time: str | None

    division: str | None
    district: str | None
    upazila: str | None
    location: str | None

    accident_category: Literal[
        "Road", "Railway", "Level Crossing"
    ]

    accident_type: str | None
    vehicle_types: list[str]

    fatalities: int | None = Field(ge=0)
    fatality_qualifier: Literal[
        "reported", "minimum"
    ] | None

    injuries: int | None = Field(ge=0)
    injury_qualifier: Literal[
        "reported", "minimum"
    ] | None


# Human-approved event creation request
class EventCreationRequest(BaseModel):

    model_config = ConfigDict(extra="forbid")

    mention_ids: list[str] = Field(
        min_length=1,
        max_length=100
    )

    accident: EventDetails

    conflict_notes: str | None = None

    confirmed: Literal[True]


# Confirm event creation and mention assignment
class EventCreationResponse(BaseModel):

    event_id: str
    mention_ids: list[str]
    verification_status: Literal["reviewed"] = "reviewed"

# Retrieve consolidated accident events
class RegisteredEvent(BaseModel):

    event_id: str

    accident: EventDetails

    verification_status: Literal[
        "pending", "reviewed", "uncertain"
    ]

    conflict_notes: str | None

    supporting_report_count: int = Field(ge=0)

    linked_mention_count: int = Field(ge=0)

# Link additional mentions to an existing event
class EventLinkRequest(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )

    event_id: str = Field(min_length=1)

    mention_ids: list[str] = Field(
        min_length=1,
        max_length=100
    )

    review_notes: str = Field(
        min_length=1,
        max_length=5000
    )

    confirmed: Literal[True]
