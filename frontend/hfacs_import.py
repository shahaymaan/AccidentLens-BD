import csv
import hashlib
import io

import streamlit as st

from api_client import api_request, APIError

from hfacs_assessment import (
    STATUS_LABELS,
    validate_review_inputs
)


STATUS_CODES = {
    label.casefold(): code
    for code, label in STATUS_LABELS.items()
}


PROFILE_COLUMNS = [
    "Timestamp",
    "Consent",
    "Evaluator ID",
    "Professional role",
    "Expertise",
    "Years of experience",
    "Transport modes",
    "HFACS experience",
    "Event ID",
    "Taxonomy version"
]


FACTOR_COLUMNS = [
    "Evidence status",
    "Confidence",
    "Reasoning",
    "Evidence reference"
]


FINAL_COLUMNS = [
    "Factor relationships",
    "Additional observations",
    "Confirmed"
]


def expected_columns(taxonomy):

    columns = PROFILE_COLUMNS.copy()

    for category in taxonomy["categories"]:

        for field in FACTOR_COLUMNS:

            columns.append(
                f"{category['id']} - {field}"
            )

    return columns + FINAL_COLUMNS


def parse_expert_response(row, event_id, taxonomy):

    def value(column):

        return (row.get(column) or "").strip()

    if value("Consent").casefold() != "yes":

        raise ValueError("Participation consent is missing.")

    if value("Confirmed").casefold() != "yes":

        raise ValueError("Final confirmation is missing.")

    if value("Event ID") != event_id:

        raise ValueError(
            "Response belongs to a different accident."
        )

    if value("Taxonomy version") != taxonomy["version"]:

        raise ValueError("Taxonomy version does not match.")

    evaluator_id = value("Evaluator ID")

    assessments = []

    for category in taxonomy["categories"]:

        factor_id = category["id"]

        status = value(
            f"{factor_id} - Evidence status"
        )

        confidence = value(
            f"{factor_id} - Confidence"
        )

        reasoning = value(
            f"{factor_id} - Reasoning"
        )

        reference = value(
            f"{factor_id} - Evidence reference"
        )

        # Entirely blank categories remain unassessed
        if not any([
            status,
            confidence,
            reasoning,
            reference
        ]):

            continue

        status_code = STATUS_CODES.get(
            status.casefold()
        )

        if status_code is None:

            raise ValueError(
                f"{factor_id}: Invalid or missing evidence status."
            )

        assessments.append({
            "factor_id": factor_id,
            "evidence_status": status_code,
            "confidence": confidence.casefold(),
            "reasoning": reasoning,
            "evidence_reference": reference or None
        })

    relationships = []

    seen_pairs = set()

    for line in value("Factor relationships").splitlines():

        if not line.strip():

            continue

        parts = [
            part.strip()
            for part in line.split("|", 3)
        ]

        if len(parts) != 4:

            raise ValueError(
                "Invalid relationship format. Expected "
                "source ID | target ID | confidence | reasoning."
            )

        source, target, confidence, reasoning = parts

        source = source.upper()
        target = target.upper()

        pair = (source, target)

        if pair in seen_pairs:

            raise ValueError(
                f"Duplicate relationship: {source} -> {target}."
            )

        seen_pairs.add(pair)

        relationships.append({
            "source_factor_id": source,
            "target_factor_id": target,
            "confidence": confidence.casefold(),
            "reasoning": reasoning
        })

    years = value("Years of experience")

    if years:

        if not years.isascii() or not years.isdigit():

            raise ValueError(
                "Years of experience must be a "
                "nonnegative whole number."
            )

        years = int(years)

    else:

        years = None

    modes = [
        mode.strip()
        for mode in value("Transport modes").split(",")
        if mode.strip()
    ]

    if not set(modes).issubset({
        "Road",
        "Railway",
        "Level Crossing"
    }):

        raise ValueError("Invalid transportation mode.")

    errors = validate_review_inputs(
        evaluator_id,
        assessments,
        relationships,
        True
    )

    if errors:

        raise ValueError("; ".join(errors))

    return {
        "event_id": event_id,
        "evaluator_id": evaluator_id,
        "assessment_mode": "independent_expert",
        "collection_method": "google_forms",
        "taxonomy_version": taxonomy["version"],
        "professional_role": (
            value("Professional role") or None
        ),
        "expertise": value("Expertise") or None,
        "years_experience": years,
        "transport_modes": modes,
        "hfacs_experience": (
            value("HFACS experience") or None
        ),
        "consent": True,
        "additional_observations": (
            value("Additional observations") or None
        ),
        "assessments": assessments,
        "relationships": relationships,
        "confirmed": True
    }


def parse_expert_csv(content, event_id, taxonomy):

    decoded = content.decode("utf-8-sig")

    reader = csv.DictReader(
        io.StringIO(decoded, newline=""),
        strict=True
    )

    headers = reader.fieldnames or []

    if len(headers) != len(set(headers)):

        raise ValueError("Duplicate CSV column names.")

    missing = set(
        expected_columns(taxonomy)
    ) - set(headers)

    if missing:

        raise ValueError(
            "Missing CSV columns: "
            + ", ".join(sorted(missing))
        )

    payloads = []
    errors = []
    skipped = []

    seen_evaluators = set()

    for row_number, row in enumerate(reader, start=2):

        if None in row or any(
            item is None for item in row.values()
        ):

            errors.append(
                f"Row {row_number}: Invalid number of columns."
            )

            continue

        if not any(
            item.strip() for item in row.values()
        ):

            continue

        consent = row["Consent"].strip().casefold()

        if consent == "no":

            skipped.append(
                f"Row {row_number}: Participation declined."
            )

            continue

        try:

            payload = parse_expert_response(
                row,
                event_id,
                taxonomy
            )

            evaluator = payload["evaluator_id"]

            if evaluator in seen_evaluators:

                raise ValueError(
                    "Duplicate evaluator response in CSV."
                )

            seen_evaluators.add(evaluator)

            payloads.append(payload)

        except ValueError as error:

            errors.append(
                f"Row {row_number}: {error}"
            )

    return payloads, errors, skipped


def show_expert_import(api_key, event_id, taxonomy):

    st.subheader("Expert response import")

    st.write(
        "Upload the CSV exported from the accident-specific "
        "Google Forms questionnaire."
    )

    st.caption(
        "Blank HFACS categories remain unassessed. "
        "Original evaluator judgments are not modified."
    )

    uploaded = st.file_uploader(
        "Upload Google Forms responses",
        type=["csv"],
        key=f"hfacs_import_file_{event_id}"
    )

    if uploaded is None:

        return

    content = uploaded.getvalue()

    fingerprint = hashlib.sha256(
        content
    ).hexdigest()[:20]

    prefix = (
        f"hfacs_import_{event_id}_{fingerprint}_"
    )

    try:

        payloads, errors, skipped = parse_expert_csv(
            content,
            event_id,
            taxonomy
        )

    except (UnicodeError, csv.Error, ValueError) as error:

        st.error(f"Invalid CSV: {error}")

        return

    col1, col2, col3 = st.columns(3)

    col1.metric("Valid responses", len(payloads))
    col2.metric("Invalid responses", len(errors))
    col3.metric("Declined participation", len(skipped))

    for message in skipped:

        st.info(message)

    for error in errors:

        st.error(error)

    if errors:

        st.warning(
            "Resolve invalid responses before importing. "
            "No responses have been submitted by this attempt."
        )

        return

    if not payloads:

        st.info("No eligible responses to import.")

        return

    st.dataframe([
        {
            "Evaluator ID": payload["evaluator_id"],
            "Professional role": payload["professional_role"],
            "Assessed factors": len(payload["assessments"]),
            "Relationships": len(payload["relationships"]),
            "Assessment mode": payload["assessment_mode"]
        }
        for payload in payloads
    ])

    with st.expander("Preview structured expert responses"):

        st.json(payloads)

    confirmed = st.checkbox(
        "I confirm that these responses were collected "
        "with consent and have been reviewed for import.",
        key=prefix + "confirmed"
    )

    if st.button(
        "Import expert assessments",
        type="primary",
        key=prefix + "submit",
        disabled=not confirmed
    ):

        results = []

        for payload in payloads:

            evaluator = payload["evaluator_id"]

            try:

                saved = api_request(
                    "POST",
                    "/hfacs/reviews",
                    api_key=api_key,
                    payload=payload
                )

                results.append({
                    "Evaluator ID": evaluator,
                    "Result": "Imported",
                    "Review ID": saved["review_id"]
                })

            except APIError as error:

                if error.status_code == 409:

                    result = "Duplicate - not imported"

                else:

                    result = f"Rejected: {error}"

                results.append({
                    "Evaluator ID": evaluator,
                    "Result": result,
                    "Review ID": None
                })

        st.session_state[prefix + "results"] = results

    results = st.session_state.get(
        prefix + "results"
    )

    if results is not None:

        imported = sum(
            item["Result"] == "Imported"
            for item in results
        )

        st.write(
            f"{imported} of {len(results)} "
            "responses imported in the last attempt."
        )

        st.dataframe(results)