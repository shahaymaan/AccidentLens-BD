import hashlib

import streamlit as st

from api_client import api_request, APIError
from consolidation import event_label
from database import format_casualty
from hfacs_expert import show_hfacs_expert
from hfacs_matrix import show_assessment_matrix
from hfacs_agreement import show_expert_agreement

from hfacs_assessment import (
    show_factor_assessment,
    show_relationship_assessments,
    validate_review_inputs
)


def own_independent_reviews(reviews, evaluator_id):

    return {
        review["event_id"]: review
        for review in reviews
        if (
            review["evaluator_id"] == evaluator_id
            and review["assessment_mode"] == "independent_expert"
        )
    }


def build_case_queue(events, completed):

    return [
        {
            "Event ID": event["event_id"],
            "Date": event["accident"].get("accident_date"),
            "District": event["accident"].get("district"),
            "Location": event["accident"].get("location"),
            "Category": event["accident"]["accident_category"],
            "Accident type": event["accident"].get("accident_type"),
            "Status": (
                "Completed"
                if event["event_id"] in completed
                else "Pending"
            )
        }
        for event in events
    ]


def show_readable_accident(accident):

    fields = {
        "Accident date": "accident_date",
        "Accident time": "accident_time",
        "Division": "division",
        "District": "district",
        "Upazila": "upazila",
        "Location": "location",
        "Accident category": "accident_category",
        "Accident type": "accident_type"
    }

    for label, field in fields.items():

        st.write(
            f"**{label}:** "
            f"{accident.get(field) or 'Unknown / not reported'}"
        )

    vehicles = accident.get("vehicle_types", [])

    st.write(
        "**Vehicles involved:** "
        + (", ".join(vehicles) or "Not reported")
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Fatalities",
        format_casualty(
            accident.get("fatalities"),
            accident.get("fatality_qualifier")
        )
    )

    col2.metric(
        "Injuries",
        format_casualty(
            accident.get("injuries"),
            accident.get("injury_qualifier")
        )
    )

    if "reported_factors" in accident:

        factors = accident.get("reported_factors") or []

        st.write(
            "**Reported factors:** "
            + ("; ".join(factors) or "None reported")
        )

    if accident.get("evidence_notes"):

        st.write("**Extracted evidence notes**")

        st.write(accident["evidence_notes"])


def show_case_evidence(event, reports):

    st.subheader("Accident evidence")

    st.caption(event["event_id"])

    show_readable_accident(event["accident"])

    supporting = [
        report for report in reports
        if report.get("event_id") == event["event_id"]
    ]

    st.subheader("Supporting source reports")

    st.caption(
        f"{len(supporting)} linked source mentions"
    )

    for report in supporting:

        with st.expander(
            f"{report['source']} | "
            f"{report['mention_id']}"
        ):

            st.write(
                "**Publication date:** "
                + (report.get("publication_date") or "Unknown")
            )

            st.write(
                "**Original URL:** "
                + report["source_url"]
            )

            show_readable_accident(report["accident"])

    st.caption(
        "These are structured source extracts. "
        "Consult original sources where available."
    )


def show_native_workspace(api_key, retrieve_all):

    st.header("Independent Expert Workspace")

    st.info(
        "Assess accident cases independently. "
        "AI-generated suggestions and other evaluators' "
        "judgments are not displayed here."
    )

    st.caption(
        "Research prototype: use assigned pseudonymous IDs. "
        "The shared API key does not enforce evaluator-level "
        "access restrictions."
    )

    with st.expander("Evaluator profile", expanded=True):

        evaluator_id = st.text_input(
            "Evaluator ID",
            max_chars=100,
            key="native_expert_id"
        ).strip()

        col1, col2 = st.columns(2)

        role = col1.text_input(
            "Professional role",
            max_chars=200,
            key="native_expert_role"
        )

        expertise = col2.text_input(
            "Area of expertise",
            max_chars=500,
            key="native_expert_expertise"
        )

        years = st.text_input(
            "Years of experience (optional)",
            key="native_expert_years"
        ).strip()

        modes = st.multiselect(
            "Transport modes",
            ["Road", "Railway", "Level Crossing"],
            key="native_expert_modes"
        )

        experience = st.selectbox(
            "HFACS experience",
            [
                "No previous experience",
                "Familiar with the framework",
                "Previous research or assessment experience",
                "Extensive professional experience"
            ],
            index=None,
            key="native_expert_experience"
        )

    if not evaluator_id:

        st.info("Enter your evaluator ID to open the case queue.")

        return

    if years and (
        not years.isascii()
        or not years.isdigit()
    ):

        st.error(
            "Years of experience must be a nonnegative integer."
        )

        return

    try:

        taxonomy = api_request(
            "GET",
            "/hfacs/taxonomy",
            api_key=api_key
        )

        events = [
            event for event in retrieve_all("/events")
            if event["verification_status"] == "reviewed"
        ]

        reviews = retrieve_all("/hfacs/reviews")

    except APIError as error:

        st.error(f"Unable to load expert workspace: {error}")

        return

    if not events:

        st.info("No reviewed accident events are available.")

        return

    completed = own_independent_reviews(
        reviews,
        evaluator_id
    )

    events_by_id = {
        event["event_id"]: event
        for event in events
    }

    completed_count = sum(
        event_id in completed
        for event_id in events_by_id
    )

    pending_count = len(events) - completed_count

    st.subheader("My assessment progress")

    col1, col2, col3 = st.columns(3)

    col1.metric("Available accidents", len(events))
    col2.metric("Completed", completed_count)
    col3.metric("Pending", pending_count)

    progress = completed_count / len(events)

    st.progress(
        progress,
        text=f"Assessment completion: {progress:.1%}"
    )
    with st.expander("View my assessment matrix"):

        show_assessment_matrix(
            events,
            completed,
            taxonomy
        )
    receipt_key = f"native_expert_receipt_{evaluator_id}"

    if receipt_key in st.session_state:

        st.success(st.session_state[receipt_key])

    st.divider()

    st.subheader("Accident assessment queue")

    col1, col2 = st.columns(2)

    category = col1.selectbox(
        "Accident category",
        ["All categories", "Road", "Railway", "Level Crossing"],
        key="native_expert_category"
    )

    status_filter = col2.selectbox(
        "Assessment status",
        ["Pending", "Completed", "All"],
        key="native_expert_status"
    )

    queue = build_case_queue(events, completed)

    filtered = [
        row for row in queue
        if (
            category == "All categories"
            or row["Category"] == category
        )
        and (
            status_filter == "All"
            or row["Status"] == status_filter
        )
    ]

    if not filtered:

        st.info("No cases match the selected filters.")

        return

    st.dataframe(
        filtered,
        hide_index=True
    )

    options = [
        row["Event ID"]
        for row in filtered
    ]

    event_key = "native_expert_selected_event"

    if (
        event_key in st.session_state
        and st.session_state[event_key] not in options
    ):

        del st.session_state[event_key]

    event_id = st.selectbox(
        "Select accident to assess",
        options,
        format_func=lambda value: event_label(
            events_by_id[value]
        ),
        key=event_key
    )

    if event_id in completed:

        review = completed[event_id]

        st.success(
            "You have already completed this accident assessment."
        )

        st.caption(
            f"Collection method: {review['collection_method']}"
        )

        with st.expander("My saved assessment"):

            st.json(review)

        return

    event = events_by_id[event_id]

    try:

        reports = retrieve_all("/reports")

    except APIError as error:

        st.error(f"Unable to load source reports: {error}")

        return

    token = hashlib.sha256(
        repr((
            evaluator_id,
            event_id,
            taxonomy["version"]
        )).encode("utf-8")
    ).hexdigest()[:24]

    prefix = f"native_assessment_{token}_"

    categories = sorted(
        taxonomy["categories"],
        key=lambda item: (
            item["level"],
            item["id"]
        )
    )

    categories_by_id = {
        category["id"]: category
        for category in categories
    }

    st.divider()

    evidence_column, assessment_column = st.columns([2, 3])

    with evidence_column:

        show_case_evidence(event, reports)

    with assessment_column:

        st.subheader("Independent HFACS classification")

        st.caption(
            "Review Level I through Level V. "
            "Unselected categories remain unassessed. "
            "Save the current case before switching accidents."
        )

        selected = st.multiselect(
            "Select relevant HFACS factors",
            list(categories_by_id),
            format_func=lambda value: (
                f"{value} - "
                f"{categories_by_id[value]['name']}"
            ),
            key=prefix + "selected"
        )

        assessments = [
            show_factor_assessment(
                categories_by_id[factor_id],
                prefix
            )
            for factor_id in selected
        ]

        if not assessments:

            return

        relationships = show_relationship_assessments(
            assessments,
            categories_by_id,
            prefix
        )

        observations = st.text_area(
            "Additional observations",
            max_chars=10000,
            key=prefix + "observations"
        )

        st.divider()

        confirmed = st.checkbox(
            "I consent to storage and confirm that "
            "this assessment represents my own "
            "independent judgment.",
            key=prefix + "confirmed"
        )

        if st.button(
            "Save assessment and continue",
            type="primary",
            key=prefix + "submit"
        ):

            errors = validate_review_inputs(
                evaluator_id,
                assessments,
                relationships,
                confirmed
            )

            if errors:

                for error in errors:

                    st.error(error)

                return

            payload = {
                "event_id": event_id,
                "evaluator_id": evaluator_id,
                "assessment_mode": "independent_expert",
                "collection_method": "manual",
                "taxonomy_version": taxonomy["version"],
                "professional_role": role.strip() or None,
                "expertise": expertise.strip() or None,
                "years_experience": int(years) if years else None,
                "transport_modes": modes,
                "hfacs_experience": experience,
                "consent": True,
                "additional_observations": (
                    observations.strip() or None
                ),
                "assessments": assessments,
                "relationships": relationships,
                "confirmed": True
            }

            try:

                saved = api_request(
                    "POST",
                    "/hfacs/reviews",
                    api_key=api_key,
                    payload=payload
                )

                st.session_state[receipt_key] = (
                    "Assessment saved successfully. "
                    f"Review ID: {saved['review_id']}"
                )

                st.rerun()

            except APIError as error:

                st.error(
                    f"Unable to save assessment: {error}"
                )


def show_collaborative_workspace(api_key, retrieve_all):

    view = st.radio(
        "Collaborative assessment workspace",
        [
            "Expert Workspace",
            "Google Forms - Share and Import",
            "Agreement Analysis"
        ],
        horizontal=True,
        key="collaborative_workspace_view"
    )

    if view == "Expert Workspace":

        show_native_workspace(
            api_key,
            retrieve_all
        )

    elif view == "Google Forms - Share and Import":

        show_hfacs_expert(
            api_key,
            retrieve_all
        )

    else:

        show_expert_agreement(
            api_key,
            retrieve_all
        )