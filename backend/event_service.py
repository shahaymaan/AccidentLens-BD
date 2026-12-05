from uuid import uuid4
from contextlib import closing

from backend.database import get_connection

from backend.schemas import (
    EventCreationRequest,
    EventCreationResponse,
    EventLinkRequest
)

from backend.feature_service import adapt_mention
from backend.registration_service import validate_casualties
from scripts.extract_llm import AccidentMention


class MentionNotFoundError(Exception):
    pass


class EventConflictError(Exception):
    pass


# Create a human-reviewed accident event
def create_event(request: EventCreationRequest):

    mention_ids = request.mention_ids

    if len(mention_ids) != len(set(mention_ids)):

        raise ValueError(
            "Duplicate mention IDs are not permitted."
        )

    # Reuse existing accident validation
    accident = AccidentMention(
        **request.accident.model_dump(),
        reported_factors=[],
        evidence_notes=None
    )

    adapted = adapt_mention(accident)

    validate_casualties(accident)

    event_id = "A-" + uuid4().hex

    event_data = request.accident.model_dump()

    for field in [
        "accident_date",
        "accident_time",
        "district",
        "upazila",
        "location",
        "accident_category"
    ]:

        event_data[field] = adapted[field] or None

    event_data["vehicle_types"] = (
        adapted["vehicle_types"] or None
    )

    event_data.update({
        "event_id": event_id,
        "verification_status": "reviewed",
        "conflict_notes": request.conflict_notes
    })

    # Validate response before modifying the database
    response = EventCreationResponse(
        event_id=event_id,
        mention_ids=mention_ids
    )

    placeholders = ",".join(
        "?" for _ in mention_ids
    )

    with closing(get_connection()) as connection:

        with connection:

            # Prevent concurrent conflicting event assignments
            connection.execute("BEGIN IMMEDIATE")

            existing_mentions = connection.execute(
                f"""
                SELECT mention_id, event_id
                FROM accident_mentions
                WHERE mention_id IN ({placeholders})
                """,
                mention_ids
            ).fetchall()

            found_ids = {
                row["mention_id"]
                for row in existing_mentions
            }

            missing_ids = set(mention_ids) - found_ids

            if missing_ids:

                raise MentionNotFoundError(
                    "Mention not found: "
                    + ", ".join(sorted(missing_ids))
                )

            # Prevent assignment to multiple events
            for row in existing_mentions:

                if row["event_id"] is not None:

                    raise EventConflictError(
                        "One or more mentions are already "
                        "assigned to an accident event."
                    )

            # Save consolidated accident information
            connection.execute("""

                INSERT INTO accident_events (
                    event_id,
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
                    verification_status,
                    conflict_notes
                )
                VALUES (
                    :event_id,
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
                    :verification_status,
                    :conflict_notes
                )

            """, event_data)

            # Link approved mentions to the new event
            connection.execute(
                f"""
                UPDATE accident_mentions

                SET event_id = ?,
                    annotation_status = 'reviewed'

                WHERE mention_id IN ({placeholders})
                """,
                [event_id, *mention_ids]
            )

    return response

class EventNotFoundError(Exception):
    pass


# Link additional mentions to an existing reviewed event
def link_mentions(request: EventLinkRequest):

    mention_ids = request.mention_ids

    if len(mention_ids) != len(set(mention_ids)):

        raise ValueError(
            "Duplicate mention IDs are not permitted."
        )

    response = EventCreationResponse(
        event_id=request.event_id,
        mention_ids=mention_ids
    )

    placeholders = ",".join(
        "?" for _ in mention_ids
    )

    with closing(get_connection()) as connection:

        with connection:

            connection.execute("BEGIN IMMEDIATE")

            event = connection.execute("""

                SELECT
                    verification_status,
                    conflict_notes

                FROM accident_events

                WHERE event_id = ?

            """, (request.event_id,)).fetchone()

            if event is None:

                raise EventNotFoundError(
                    "Accident event not found."
                )

            if event["verification_status"] != "reviewed":

                raise EventConflictError(
                    "The existing event must be reviewed."
                )

            rows = connection.execute(
                f"""
                SELECT mention_id, event_id

                FROM accident_mentions

                WHERE mention_id IN ({placeholders})
                """,
                mention_ids
            ).fetchall()

            found_ids = {
                row["mention_id"] for row in rows
            }

            missing_ids = set(mention_ids) - found_ids

            if missing_ids:

                raise MentionNotFoundError(
                    "Mention not found: "
                    + ", ".join(sorted(missing_ids))
                )

            if any(
                row["event_id"] is not None
                for row in rows
            ):

                raise EventConflictError(
                    "One or more mentions are already "
                    "assigned to an accident event."
                )

            # Assign additional mentions
            connection.execute(
                f"""
                UPDATE accident_mentions

                SET event_id = ?,
                    annotation_status = 'reviewed'

                WHERE mention_id IN ({placeholders})
                """,
                [request.event_id, *mention_ids]
            )

            # Preserve previous notes and append new evidence
            previous_notes = event["conflict_notes"] or ""

            new_notes = (
                previous_notes
                + "\nAdditional report review: "
                + request.review_notes
            ).strip()

            connection.execute("""

                UPDATE accident_events

                SET conflict_notes = ?

                WHERE event_id = ?

            """, (new_notes, request.event_id))

    return response
