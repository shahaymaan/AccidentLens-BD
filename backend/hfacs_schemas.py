from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    model_validator
)


# Accepted assessment categories
EvidenceStatus = Literal[
    "supported",
    "hypothesis",
    "reported_unverified",
    "contradicted",
    "assessed_absent",
    "insufficient_information",
    "not_applicable"
]


ConfidenceLevel = Literal[
    "low",
    "medium",
    "high"
]


AssessmentMode = Literal[
    "individual",
    "independent_expert"
]


CollectionMethod = Literal[
    "manual",
    "google_forms"
]


TransportMode = Literal[
    "Road",
    "Railway",
    "Level Crossing"
]


# Common validation configuration
class HFACSBaseModel(BaseModel):

    model_config = ConfigDict(
        extra="forbid",
        str_strip_whitespace=True
    )


# Individual factor assessment
class HFACSFactorAssessment(HFACSBaseModel):

    factor_id: str = Field(
        min_length=1,
        max_length=20
    )

    evidence_status: EvidenceStatus

    confidence: ConfidenceLevel

    reasoning: str = Field(
        min_length=1,
        max_length=5000
    )

    evidence_reference: str | None = Field(
        default=None,
        min_length=1,
        max_length=5000
    )

    @model_validator(mode="after")
    def validate_evidence(self):

        reference_required = {
            "supported",
            "reported_unverified",
            "contradicted",
            "assessed_absent"
        }

        if (
            self.evidence_status in reference_required
            and not self.evidence_reference
        ):

            raise ValueError(
                "An evidence reference is required "
                "for the selected evidence status."
            )

        return self


# Evaluator-proposed influence relationship
class HFACSFactorRelationship(HFACSBaseModel):

    source_factor_id: str = Field(
        min_length=1,
        max_length=20
    )

    target_factor_id: str = Field(
        min_length=1,
        max_length=20
    )

    confidence: ConfidenceLevel

    reasoning: str = Field(
        min_length=1,
        max_length=5000
    )

    @model_validator(mode="after")
    def validate_relationship(self):

        if self.source_factor_id == self.target_factor_id:

            raise ValueError(
                "A factor cannot influence itself."
            )

        return self


# Common researcher and expert review structure
class HFACSReviewData(HFACSBaseModel):

    event_id: str = Field(
        min_length=1,
        max_length=100
    )

    evaluator_id: str = Field(
        min_length=1,
        max_length=100
    )

    assessment_mode: AssessmentMode

    collection_method: CollectionMethod = "manual"

    taxonomy_version: str = Field(
        min_length=1,
        max_length=20
    )

    professional_role: str | None = Field(
        default=None,
        max_length=200
    )

    expertise: str | None = Field(
        default=None,
        max_length=500
    )

    years_experience: int | None = Field(
        default=None,
        ge=0
    )

    transport_modes: list[TransportMode] = Field(
        default_factory=list
    )

    hfacs_experience: str | None = Field(
        default=None,
        max_length=500
    )

    consent: StrictBool

    additional_observations: str | None = Field(
        default=None,
        max_length=10000
    )

    assessments: list[HFACSFactorAssessment] = Field(
        min_length=1,
        max_length=25
    )

    relationships: list[HFACSFactorRelationship] = Field(
        default_factory=list,
        max_length=100
    )

    @model_validator(mode="after")
    def validate_review(self):

        if (
            self.assessment_mode == "independent_expert"
            and not self.consent
        ):

            raise ValueError(
                "Independent expert consent is required."
            )

        if (
            self.collection_method == "google_forms"
            and self.assessment_mode != "independent_expert"
        ):

            raise ValueError(
                "Google Forms responses must be "
                "independent expert assessments."
            )

        factor_ids = [
            assessment.factor_id
            for assessment in self.assessments
        ]

        if len(factor_ids) != len(set(factor_ids)):

            raise ValueError(
                "Duplicate factor assessments are not allowed."
            )

        assessments_by_id = {
            assessment.factor_id: assessment
            for assessment in self.assessments
        }

        relationship_pairs = set()

        eligible_statuses = {
            "supported",
            "hypothesis",
            "reported_unverified"
        }

        for relationship in self.relationships:

            source = relationship.source_factor_id
            target = relationship.target_factor_id

            if (
                source not in assessments_by_id
                or target not in assessments_by_id
            ):

                raise ValueError(
                    "Both relationship factors must "
                    "belong to the current review."
                )

            if (
                assessments_by_id[source].evidence_status
                not in eligible_statuses
                or assessments_by_id[target].evidence_status
                not in eligible_statuses
            ):

                raise ValueError(
                    "Relationships must involve supported, "
                    "hypothesized or reported factors."
                )

            pair = (source, target)

            if pair in relationship_pairs:

                raise ValueError(
                    "Duplicate factor relationships "
                    "are not allowed."
                )

            relationship_pairs.add(pair)

        return self


# Human-confirmed assessment submission
class HFACSReviewRequest(HFACSReviewData):

    confirmed: StrictBool

    @model_validator(mode="after")
    def validate_confirmation(self):

        if not self.confirmed:

            raise ValueError(
                "Human confirmation is required "
                "before saving an assessment."
            )

        return self


# Stored assessment response
class HFACSReviewRecord(HFACSReviewData):

    review_id: str

    created_at: str


# Evidence-guided category retrieval request
class HFACSSuggestionRequest(HFACSBaseModel):

    event_id: str = Field(
        min_length=1,
        max_length=100
    )

    additional_observations: str = Field(
        default="",
        max_length=20000
    )

    top_k: int = Field(
        default=5,
        ge=1,
        le=25
    )


# Individual category suggestion
class HFACSSuggestion(HFACSBaseModel):

    factor_id: str

    name: str

    level: int = Field(
        ge=1,
        le=5
    )

    relevance_score: float = Field(
        ge=0,
        le=1
    )

    definition: str

    evidence_required: str

    question: str


# Category retrieval response
class HFACSSuggestionResponse(HFACSBaseModel):

    event_id: str

    taxonomy_version: str

    method: str

    suggestions: list[HFACSSuggestion]

    requires_human_review: Literal[True] = True