import json

from pathlib import Path
from uuid import uuid4

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from backend.database import get_connection

from backend.hfacs_schemas import (
    HFACSReviewRequest,
    HFACSReviewRecord,
    HFACSSuggestionRequest,
    HFACSSuggestion,
    HFACSSuggestionResponse
)


# HFACS taxonomy location
TAXONOMY_PATH = (
    Path(__file__).resolve().parent
    / "hfacs_taxonomy.json"
)


# Domain-specific errors
class HFACSEventNotFoundError(Exception):
    pass


class HFACSValidationError(Exception):
    pass


class DuplicateHFACSReviewError(Exception):
    pass


# Load the configurable taxonomy
def load_taxonomy():

    return json.loads(
        TAXONOMY_PATH.read_text(
            encoding="utf-8"
        )
    )


# Verify that the accident exists and is reviewed
def require_reviewed_event(connection, event_id):

    event = connection.execute("""
        SELECT event_id, verification_status
        FROM accident_events
        WHERE event_id = ?
    """, (event_id,)).fetchone()

    if event is None:

        raise HFACSEventNotFoundError(
            "Accident event was not found."
        )

    if event["verification_status"] != "reviewed":

        raise HFACSValidationError(
            "HFACS assessment requires a reviewed "
            "accident event."
        )

    return event


# Retrieve available source-level evidence
def collect_event_evidence(event_id):

    connection = get_connection()

    try:

        require_reviewed_event(
            connection,
            event_id
        )

        mentions = connection.execute("""
            SELECT reported_factors, evidence_notes
            FROM accident_mentions
            WHERE event_id = ?
        """, (event_id,)).fetchall()

        evidence_parts = []

        for mention in mentions:

            raw_factors = mention["reported_factors"]

            if raw_factors:

                try:

                    factors = json.loads(raw_factors)

                    if isinstance(factors, list):

                        evidence_parts.extend(
                            str(factor)
                            for factor in factors
                            if factor
                        )

                    elif isinstance(factors, str):

                        evidence_parts.append(factors)

                except json.JSONDecodeError:

                    evidence_parts.append(raw_factors)

            if mention["evidence_notes"]:

                evidence_parts.append(
                    mention["evidence_notes"]
                )

        # Remove identical evidence strings
        unique_parts = list(
            dict.fromkeys(evidence_parts)
        )

        return "\n".join(unique_parts)

    finally:

        connection.close()


# Generate evidence-guided category suggestions
def suggest_hfacs_categories(
    request: HFACSSuggestionRequest
):

    taxonomy = load_taxonomy()

    categories = taxonomy["categories"]

    source_evidence = collect_event_evidence(
        request.event_id
    )

    query = "\n".join([
        source_evidence,
        request.additional_observations
    ]).strip()

    method = "TF-IDF and cosine similarity"

    if not query:

        return HFACSSuggestionResponse(
            event_id=request.event_id,
            taxonomy_version=taxonomy["version"],
            method=method,
            suggestions=[]
        )

    # Construct one searchable document per category
    documents = []

    for category in categories:

        document = " ".join([
            category["name"],
            category["definition"],
            " ".join(category["keywords"])
        ])

        documents.append(document)

    # Fit only on the taxonomy documents
    vectorizer = TfidfVectorizer(
        lowercase=True,
        stop_words="english",
        ngram_range=(1, 2)
    )

    taxonomy_vectors = vectorizer.fit_transform(
        documents
    )

    query_vector = vectorizer.transform(
        [query]
    )

    scores = cosine_similarity(
        query_vector,
        taxonomy_vectors
    )[0]

    ranked_indices = sorted(
        range(len(categories)),
        key=lambda index: scores[index],
        reverse=True
    )

    suggestions = []

    for index in ranked_indices:

        score = float(scores[index])

        if score <= 0:

            continue

        category = categories[index]

        suggestions.append(
            HFACSSuggestion(
                factor_id=category["id"],
                name=category["name"],
                level=category["level"],
                relevance_score=round(
                    min(score, 1.0),
                    6
                ),
                definition=category["definition"],
                evidence_required=category[
                    "evidence_required"
                ],
                question=category["question"]
            )
        )

        if len(suggestions) >= request.top_k:

            break

    return HFACSSuggestionResponse(
        event_id=request.event_id,
        taxonomy_version=taxonomy["version"],
        method=method,
        suggestions=suggestions
    )


# Validate taxonomy version and category IDs
def validate_taxonomy_references(request):

    taxonomy = load_taxonomy()

    if request.taxonomy_version != taxonomy["version"]:

        raise HFACSValidationError(
            "The submitted taxonomy version does "
            "not match the active taxonomy."
        )

    valid_ids = {
        category["id"]
        for category in taxonomy["categories"]
    }

    submitted_ids = {
        assessment.factor_id
        for assessment in request.assessments
    }

    invalid_ids = submitted_ids - valid_ids

    if invalid_ids:

        raise HFACSValidationError(
            "Invalid HFACS factor IDs: "
            + ", ".join(sorted(invalid_ids))
        )


# Reconstruct a stored review and its child records
def build_review_record(connection, review_row):

    data = dict(review_row)

    review_id = data["review_id"]

    data["consent"] = bool(data["consent"])

    data["transport_modes"] = json.loads(
        data["transport_modes"] or "[]"
    )

    assessments = connection.execute("""
        SELECT
            factor_id,
            evidence_status,
            confidence,
            reasoning,
            evidence_reference
        FROM hfacs_assessments
        WHERE review_id = ?
        ORDER BY factor_id
    """, (review_id,)).fetchall()

    relationships = connection.execute("""
        SELECT
            source_factor_id,
            target_factor_id,
            confidence,
            reasoning
        FROM hfacs_relationships
        WHERE review_id = ?
        ORDER BY source_factor_id, target_factor_id
    """, (review_id,)).fetchall()

    data["assessments"] = [
        dict(row) for row in assessments
    ]

    data["relationships"] = [
        dict(row) for row in relationships
    ]

    return HFACSReviewRecord.model_validate(data)


# Save a complete human-confirmed HFACS review
def save_hfacs_review(request: HFACSReviewRequest):

    validate_taxonomy_references(request)

    connection = get_connection()

    review_id = "HF-" + uuid4().hex

    try:

        with connection:

            # Prevent concurrent duplicate submissions
            connection.execute("BEGIN IMMEDIATE")

            require_reviewed_event(
                connection,
                request.event_id
            )

            existing = connection.execute("""
                SELECT review_id
                FROM hfacs_reviews
                WHERE event_id = ?
                  AND evaluator_id = ?
                  AND assessment_mode = ?
            """, (
                request.event_id,
                request.evaluator_id,
                request.assessment_mode
            )).fetchone()

            if existing is not None:

                raise DuplicateHFACSReviewError(
                    "This evaluator has already submitted "
                    "a review for this accident and "
                    "assessment mode."
                )

            review_data = request.model_dump(
                exclude={
                    "confirmed",
                    "assessments",
                    "relationships"
                }
            )

            review_data["review_id"] = review_id

            review_data["consent"] = int(
                request.consent
            )

            review_data["transport_modes"] = json.dumps(
                request.transport_modes,
                ensure_ascii=False
            )

            connection.execute("""
                INSERT INTO hfacs_reviews (
                    review_id,
                    event_id,
                    evaluator_id,
                    assessment_mode,
                    collection_method,
                    taxonomy_version,
                    professional_role,
                    expertise,
                    years_experience,
                    transport_modes,
                    hfacs_experience,
                    consent,
                    additional_observations
                )
                VALUES (
                    :review_id,
                    :event_id,
                    :evaluator_id,
                    :assessment_mode,
                    :collection_method,
                    :taxonomy_version,
                    :professional_role,
                    :expertise,
                    :years_experience,
                    :transport_modes,
                    :hfacs_experience,
                    :consent,
                    :additional_observations
                )
            """, review_data)

            assessment_rows = [
                {
                    "review_id": review_id,
                    **assessment.model_dump()
                }
                for assessment in request.assessments
            ]

            connection.executemany("""
                INSERT INTO hfacs_assessments (
                    review_id,
                    factor_id,
                    evidence_status,
                    confidence,
                    reasoning,
                    evidence_reference
                )
                VALUES (
                    :review_id,
                    :factor_id,
                    :evidence_status,
                    :confidence,
                    :reasoning,
                    :evidence_reference
                )
            """, assessment_rows)

            relationship_rows = [
                {
                    "review_id": review_id,
                    **relationship.model_dump()
                }
                for relationship in request.relationships
            ]

            connection.executemany("""
                INSERT INTO hfacs_relationships (
                    review_id,
                    source_factor_id,
                    target_factor_id,
                    confidence,
                    reasoning
                )
                VALUES (
                    :review_id,
                    :source_factor_id,
                    :target_factor_id,
                    :confidence,
                    :reasoning
                )
            """, relationship_rows)

            stored_review = connection.execute("""
                SELECT *
                FROM hfacs_reviews
                WHERE review_id = ?
            """, (review_id,)).fetchone()

            result = build_review_record(
                connection,
                stored_review
            )

        return result

    finally:

        connection.close()


# Retrieve stored HFACS reviews
def retrieve_hfacs_reviews(
    event_id=None,
    limit=100,
    offset=0
):

    connection = get_connection()

    try:

        if event_id is None:

            rows = connection.execute("""
                SELECT *
                FROM hfacs_reviews
                ORDER BY created_at DESC, review_id
                LIMIT ? OFFSET ?
            """, (limit, offset)).fetchall()

        else:

            require_reviewed_event(
                connection,
                event_id
            )

            rows = connection.execute("""
                SELECT *
                FROM hfacs_reviews
                WHERE event_id = ?
                ORDER BY created_at DESC, review_id
                LIMIT ? OFFSET ?
            """, (
                event_id,
                limit,
                offset
            )).fetchall()

        return [
            build_review_record(connection, row)
            for row in rows
        ]

    finally:

        connection.close()