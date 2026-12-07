from datetime import date, datetime
from uuid import uuid4

import streamlit as st

from api_client import api_request, APIError


def optional_text(value):

    return value.strip() or None


def parse_count(value):

    value = value.strip()

    if not value:
        return None

    if not value.isascii() or not value.isdigit():
        raise ValueError(
            "Casualty counts must be non-negative "
            "whole numbers or blank."
        )

    return int(value)


def validate_casualty(count, qualifier, label):

    if (count is None) != (qualifier is None):

        raise ValueError(
            f"{label}: count and qualifier must both "
            "be provided or both be unknown."
        )


def validate_accident(accident):

    accident_date = accident["accident_date"]

    if accident_date is not None:

        try:

            parsed = date.fromisoformat(accident_date)

            if parsed.isoformat() != accident_date:
                raise ValueError

        except ValueError:

            raise ValueError(
                "Accident date must use YYYY-MM-DD format."
            ) from None

    accident_time = accident["accident_time"]

    if accident_time is not None:

        try:

            parsed = datetime.strptime(
                accident_time, "%H:%M"
            )

            if parsed.strftime("%H:%M") != accident_time:
                raise ValueError

        except ValueError:

            raise ValueError(
                "Accident time must use HH:MM format."
            ) from None

    validate_casualty(
        accident["fatalities"],
        accident["fatality_qualifier"],
        "Fatalities"
    )

    validate_casualty(
        accident["injuries"],
        accident["injury_qualifier"],
        "Injuries"
    )


def split_lines(value):

    return [
        line.strip()
        for line in value.splitlines()
        if line.strip()
    ]


def show_review(api_key, draft):

    st.divider()

    st.subheader("Review and register accident information")

    if draft.get("registration") is not None:

        receipt = draft["registration"]

        st.success(
            "Source report and accident mention "
            "registered successfully."
        )

        st.write("Report ID:", receipt["report_id"])
        st.write("Mention ID:", receipt["mention_id"])

        st.write(
            "Annotation status:",
            receipt["annotation_status"]
        )

        st.info(
            "The registered mention is ready for "
            "record linkage and human review."
        )

        return

    st.caption(
        "Correct the extracted information using the "
        "original report. Leave unknown values blank."
    )

    draft.setdefault("review_id", uuid4().hex)

    prefix = "review_" + draft["review_id"]

    accident = draft.get(
        "reviewed_accident",
        draft["accident"]
    )

    categories = [
        None,
        "Road",
        "Railway",
        "Level Crossing"
    ]

    qualifiers = [
        None,
        "reported",
        "minimum"
    ]

    def display_value(field):

        value = accident.get(field)

        return "" if value is None else str(value)

    def text_field(field, label):

        return st.text_input(
            label,
            value=display_value(field),
            key=f"{prefix}_{field}"
        )

    def qualifier_field(field, label):

        return st.selectbox(
            label,
            qualifiers,
            index=qualifiers.index(accident.get(field)),
            format_func=lambda value: (
                value if value is not None else "Unknown"
            ),
            key=f"{prefix}_{field}"
        )

    with st.form(prefix):

        st.write("**Temporal information**")

        col1, col2 = st.columns(2)

        with col1:

            accident_date = text_field(
                "accident_date",
                "Accident date (YYYY-MM-DD)"
            )

        with col2:

            accident_time = text_field(
                "accident_time",
                "Accident time (HH:MM)"
            )

        st.write("**Spatial information**")

        col1, col2 = st.columns(2)

        with col1:

            division = text_field(
                "division", "Division"
            )

            upazila = text_field(
                "upazila", "Upazila"
            )

        with col2:

            district = text_field(
                "district", "District"
            )

            location = text_field(
                "location", "Specific location"
            )

        st.write("**Accident characteristics**")

        col1, col2 = st.columns(2)

        with col1:

            category = st.selectbox(
                "Accident category",
                categories,
                index=categories.index(
                    accident.get("accident_category")
                ),
                format_func=lambda value: (
                    value if value is not None
                    else "Unknown"
                ),
                key=f"{prefix}_category"
            )

        with col2:

            accident_type = text_field(
                "accident_type", "Accident type"
            )

        vehicle_types = st.text_area(
            "Vehicle types (one per line)",
            value="\n".join(
                accident.get("vehicle_types") or []
            ),
            key=f"{prefix}_vehicles"
        )

        st.write("**Casualty information**")

        st.caption(
            "Blank means unknown. Enter 0 only when "
            "the source explicitly reports zero casualties."
        )

        col1, col2 = st.columns(2)

        with col1:

            fatalities = st.text_input(
                "Fatalities",
                value=display_value("fatalities"),
                max_chars=10,
                key=f"{prefix}_fatalities"
            )

            fatality_qualifier = qualifier_field(
                "fatality_qualifier",
                "Fatality qualifier"
            )

        with col2:

            injuries = st.text_input(
                "Injuries",
                value=display_value("injuries"),
                max_chars=10,
                key=f"{prefix}_injuries"
            )

            injury_qualifier = qualifier_field(
                "injury_qualifier",
                "Injury qualifier"
            )

        st.write("**Reported factors and evidence**")

        reported_factors = st.text_area(
            "Reported factors (one per line)",
            value="\n".join(
                accident.get("reported_factors") or []
            ),
            key=f"{prefix}_factors"
        )

        evidence_notes = st.text_area(
            "Evidence notes and uncertainties",
            value=display_value("evidence_notes"),
            key=f"{prefix}_evidence"
        )

        st.divider()

        st.write("**Source report details**")

        st.write("Source:", draft["source"])
        st.write("Language:", draft["language"])
        st.write("Original URL:", draft["source_url"])

        st.write(
            "Publication date:",
            draft["publication_date"] or "Unknown"
        )

        confirmed = st.checkbox(
            "I have reviewed the structured information "
            "against the source and approve registration "
            "as a pending accident mention.",
            key=f"{prefix}_confirmed"
        )

        col1, col2 = st.columns(2)

        with col1:

            save_clicked = st.form_submit_button(
                "Save review edits"
            )

        with col2:

            register_clicked = st.form_submit_button(
                "Register reviewed report",
                type="primary"
            )

    if not (save_clicked or register_clicked):
        return

    try:

        reviewed_accident = {
            "accident_date": optional_text(accident_date),
            "accident_time": optional_text(accident_time),
            "division": optional_text(division),
            "district": optional_text(district),
            "upazila": optional_text(upazila),
            "location": optional_text(location),
            "accident_category": category,
            "accident_type": optional_text(accident_type),
            "vehicle_types": split_lines(vehicle_types),
            "fatalities": parse_count(fatalities),
            "fatality_qualifier": fatality_qualifier,
            "injuries": parse_count(injuries),
            "injury_qualifier": injury_qualifier,
            "reported_factors": split_lines(
                reported_factors
            ),
            "evidence_notes": optional_text(evidence_notes)
        }

        validate_accident(reviewed_accident)

        draft["reviewed_accident"] = reviewed_accident

        st.session_state["extraction_draft"] = draft

        if save_clicked:

            st.success(
                "Review edits saved in the current session. "
                "The report has not been registered."
            )

            return

        if not confirmed:

            raise ValueError(
                "Confirm your review before registering "
                "the source report."
            )

        payload = {
            "source": draft["source"],
            "language": draft["language"],
            "source_url": draft["source_url"],
            "publication_date": draft["publication_date"],
            "accident": reviewed_accident
        }

        with st.spinner("Registering reviewed report..."):

            print(
                "Frontend registration: sending request",
                flush=True
            )

            result = api_request(
                "POST",
                "/reports/register",
                api_key=api_key,
                payload=payload
            )

            print(
                "Frontend registration: response received",
                flush=True
            )

        draft["registration"] = result

        st.session_state["extraction_draft"] = draft

        st.rerun()

    except ValueError as error:

        st.error(str(error))

    except APIError as error:

        st.error(str(error))