import json

from contextlib import closing

from backend.database import get_connection
from backend.schemas import (
    RegisteredMention,
    RegisteredEvent,
    EventDetails
)
from scripts.extract_llm import AccidentMention


# Retrieve registered reports and accident mentions
def retrieve_reports(limit=100, offset=0):

    with closing(get_connection()) as connection:

        rows = connection.execute("""

            SELECT
                m.*,
                r.source,
                r.language,
                r.source_url,
                r.publication_date,
                r.retrieved_at

            FROM accident_mentions AS m

            INNER JOIN source_reports AS r
                ON m.report_id = r.report_id

            ORDER BY
                r.retrieved_at DESC,
                m.mention_id

            LIMIT ? OFFSET ?

        """, (limit, offset)).fetchall()

    results = []

    for row in rows:

        record = dict(row)

        accident_data = {
            field: record[field]
            for field in AccidentMention.model_fields
        }

        # Restore vehicle lists from stored text
        accident_data["vehicle_types"] = [
            vehicle.strip()
            for vehicle in (
                record["vehicle_types"] or ""
            ).split(";")
            if vehicle.strip()
        ]

        # Restore reported factors from JSON
        accident_data["reported_factors"] = json.loads(
            record["reported_factors"] or "[]"
        )

        accident = AccidentMention.model_validate(
            accident_data
        )

        results.append(
            RegisteredMention(
                report_id=record["report_id"],
                mention_id=record["mention_id"],
                event_id=record["event_id"],
                source=record["source"],
                language=record["language"],
                source_url=record["source_url"],
                publication_date=record["publication_date"],
                retrieved_at=record["retrieved_at"],
                accident=accident,
                annotation_status=record["annotation_status"]
            )
        )

    return results

# Retrieve consolidated accident events
def retrieve_events(limit=100, offset=0):

    with closing(get_connection()) as connection:

        rows = connection.execute("""

            SELECT
                e.*,

                COALESCE(
                    counts.supporting_report_count, 0
                ) AS supporting_report_count,

                COALESCE(
                    counts.linked_mention_count, 0
                ) AS linked_mention_count

            FROM accident_events AS e

            LEFT JOIN (

                SELECT
                    event_id,
                    COUNT(DISTINCT report_id)
                        AS supporting_report_count,
                    COUNT(*)
                        AS linked_mention_count

                FROM accident_mentions

                WHERE event_id IS NOT NULL

                GROUP BY event_id

            ) AS counts

                ON e.event_id = counts.event_id

            ORDER BY
                e.accident_date DESC,
                e.event_id

            LIMIT ? OFFSET ?

        """, (limit, offset)).fetchall()

    results = []

    for row in rows:

        record = dict(row)

        accident_data = {
            field: record[field]
            for field in EventDetails.model_fields
        }

        # Restore the original vehicle list
        accident_data["vehicle_types"] = [
            vehicle.strip()
            for vehicle in (
                record["vehicle_types"] or ""
            ).split(";")
            if vehicle.strip()
        ]

        accident = EventDetails.model_validate(
            accident_data
        )

        results.append(
            RegisteredEvent(
                event_id=record["event_id"],
                accident=accident,
                verification_status=record[
                    "verification_status"
                ],
                conflict_notes=record[
                    "conflict_notes"
                ],
                supporting_report_count=record[
                    "supporting_report_count"
                ],
                linked_mention_count=record[
                    "linked_mention_count"
                ]
            )
        )

    return results
