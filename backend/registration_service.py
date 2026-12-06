import json

from uuid import uuid4
from datetime import datetime, timezone
from contextlib import closing

from backend.database import get_connection

from backend.schemas import (
    RegistrationRequest,
    RegistrationResponse
)

from backend.feature_service import adapt_mention


# Custom exception for an already registered report
class DuplicateReportError(Exception):
    pass


# Validate casualty counts and qualifiers
def validate_casualties(accident):

    for count, qualifier in [
        (accident.fatalities, accident.fatality_qualifier),
        (accident.injuries, accident.injury_qualifier)
    ]:

        if (count is None) != (qualifier is None):

            raise ValueError(
                "Casualty counts and qualifiers must "
                "both be provided or both be missing."
            )


# Register a source report and accident mention
def register_accident(request: RegistrationRequest):

    accident = request.accident

    # Reuse existing temporal validation
    adapted = adapt_mention(accident)

    validate_casualties(accident)

    # Generate unique persistent identifiers
    report_id = "R-" + uuid4().hex
    mention_id = "M-" + uuid4().hex

    retrieved_at = datetime.now(
        timezone.utc
    ).isoformat()

    source_data = {
        "report_id": report_id,
        "source": request.source,
        "language": request.language,
        "source_url": str(request.source_url),
        "publication_date": (
            request.publication_date.isoformat()
            if request.publication_date
            else None
        ),
        "retrieved_at": retrieved_at
    }

    mention_data = accident.model_dump()

    # Preserve missing values and original casualty counts
    for field in [
        "accident_date",
        "accident_time",
        "district",
        "upazila",
        "location",
        "accident_category"
    ]:

        mention_data[field] = adapted[field] or None

    mention_data["vehicle_types"] = (
        adapted["vehicle_types"] or None
    )

    mention_data["reported_factors"] = json.dumps(
        accident.reported_factors,
        ensure_ascii=False
    )

    mention_data.update({
        "mention_id": mention_id,
        "report_id": report_id,
        "annotation_status": "pending"
    })
    # Validate the response before saving records
    response = RegistrationResponse(
        report_id=report_id,
        mention_id=mention_id
    )
    # Save both records in one transaction
    with closing(get_connection()) as connection:

        with connection:

            cursor = connection.execute("""

                INSERT INTO source_reports (
                    report_id,
                    source,
                    language,
                    source_url,
                    publication_date,
                    retrieved_at
                )
                VALUES (
                    :report_id,
                    :source,
                    :language,
                    :source_url,
                    :publication_date,
                    :retrieved_at
                )
                ON CONFLICT(source_url) DO NOTHING

            """, source_data)

            if cursor.rowcount == 0:

                raise DuplicateReportError(
                    "This source URL is already registered."
                )

            connection.execute("""

                INSERT INTO accident_mentions (
                    mention_id,
                    report_id,
                    accident_date,
                    accident_time,
                    division,
                    district,
                    upazila,
                    location,
                    accident_category,
                    accident_type,
                    vehicle_types,
                    fatalities,
                    fatality_qualifier,
                    injuries,
                    injury_qualifier,
                    reported_factors,
                    evidence_notes,
                    annotation_status
                )
                VALUES (
                    :mention_id,
                    :report_id,
                    :accident_date,
                    :accident_time,
                    :division,
                    :district,
                    :upazila,
                    :location,
                    :accident_category,
                    :accident_type,
                    :vehicle_types,
                    :fatalities,
                    :fatality_qualifier,
                    :injuries,
                    :injury_qualifier,
                    :reported_factors,
                    :evidence_notes,
                    :annotation_status
                )

            """, mention_data)

        return response