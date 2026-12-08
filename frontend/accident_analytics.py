from collections import Counter, defaultdict

import pandas as pd
import streamlit as st

from api_client import api_request, APIError


def summarize_casualties(events, field, qualifier_field):

    known = [
        event["accident"]
        for event in events
        if event["accident"].get(field) is not None
    ]

    return {
        "available_count_sum": (
            sum(accident[field] for accident in known)
            if known else None
        ),
        "known_events": len(known),
        "unknown_events": len(events) - len(known),
        "minimum_count_events": sum(
            accident.get(qualifier_field) == "minimum"
            for accident in known
        )
    }


def accident_distribution(events, field):

    return dict(Counter(
        event["accident"].get(field)
        or "Unknown"
        for event in events
    ))


def monthly_distribution(events):

    counts = Counter()

    for event in events:

        date = event["accident"].get("accident_date")

        month = date[:7] if date else "Unknown"

        counts[month] += 1

    return dict(sorted(counts.items()))


def build_factor_frequencies(
    reviews,
    categories,
    evidence_status
):

    factor_events = defaultdict(set)
    factor_reviews = defaultdict(set)

    for review in reviews:

        for assessment in review["assessments"]:

            factor_id = assessment["factor_id"]

            if (
                factor_id not in categories
                or assessment["evidence_status"] != evidence_status
            ):

                continue

            factor_events[factor_id].add(
                review["event_id"]
            )

            factor_reviews[factor_id].add(
                review["review_id"]
            )

    rows = [
        {
            "Factor ID": factor_id,
            "Category": categories[factor_id]["name"],
            "HFACS level": categories[factor_id]["level"],
            "Distinct accidents": len(event_ids),
            "Reviews": len(factor_reviews[factor_id])
        }
        for factor_id, event_ids in factor_events.items()
    ]

    return sorted(
        rows,
        key=lambda row: (
            -row["Distinct accidents"],
            row["Factor ID"]
        )
    )


def show_distribution(title, counts, label):

    st.subheader(title)

    if not counts:

        st.info("No observations available.")

        return

    frame = pd.DataFrame([
        {
            label: name,
            "Accidents": count
        }
        for name, count in counts.items()
    ])

    st.bar_chart(
        frame,
        x=label,
        y="Accidents"
    )

    with st.expander("View underlying counts"):

        st.dataframe(frame, hide_index=True)


def show_casualty_summary(events):

    st.subheader("Reported casualty information")

    rows = []

    for label, field, qualifier in [
        ("Fatalities", "fatalities", "fatality_qualifier"),
        ("Injuries", "injuries", "injury_qualifier")
    ]:

        summary = summarize_casualties(
            events,
            field,
            qualifier
        )

        rows.append({
            "Casualty type": label,
            "Sum of available counts":
                summary["available_count_sum"],
            "Events with known counts":
                summary["known_events"],
            "Events with unknown counts":
                summary["unknown_events"],
            "Events with minimum counts":
                summary["minimum_count_events"]
        })

    st.dataframe(rows, hide_index=True)

    st.caption(
        "Available counts are summed across consolidated "
        "events only. Unknown counts are excluded, not "
        "converted to zero. Minimum counts may understate "
        "the reported casualty burden."
    )


def show_accident_analytics(api_key, retrieve_all):

    st.header("Transportation Accident Analytics")

    st.info(
        "Descriptive statistics from reviewed accident events. "
        "News-derived accident records do not necessarily "
        "represent the complete accident population."
    )

    try:

        events = [
            event for event in retrieve_all("/events")
            if event["verification_status"] == "reviewed"
        ]

        reports = retrieve_all("/reports")

        reviews = retrieve_all("/hfacs/reviews")

        taxonomy = api_request(
            "GET",
            "/hfacs/taxonomy",
            api_key=api_key
        )

    except APIError as error:

        st.error(f"Unable to retrieve analytics data: {error}")

        return

    if not events:

        st.info("No reviewed accident events are available.")

        return

    col1, col2, col3 = st.columns(3)

    category = col1.selectbox(
        "Accident category",
        ["All categories", "Road", "Railway", "Level Crossing"],
        key="analytics_category"
    )

    districts = sorted({
        event["accident"]["district"]
        for event in events
        if event["accident"].get("district")
    })

    district = col2.selectbox(
        "District",
        ["All districts"] + districts,
        key="analytics_district"
    )

    years = sorted({
        event["accident"]["accident_date"][:4]
        for event in events
        if event["accident"].get("accident_date")
    })

    year = col3.selectbox(
        "Accident year",
        ["All years"] + years,
        key="analytics_year"
    )

    selected = [
        event for event in events
        if (
            category == "All categories"
            or event["accident"]["accident_category"] == category
        )
        and (
            district == "All districts"
            or event["accident"].get("district") == district
        )
        and (
            year == "All years"
            or (
                event["accident"].get("accident_date") or ""
            )[:4] == year
        )
    ]

    if not selected:

        st.warning("No accidents match the selected filters.")

        return

    event_ids = {
        event["event_id"] for event in selected
    }

    supporting_reports = {
        report["report_id"]
        for report in reports
        if report.get("event_id") in event_ids
    }

    selected_reviews = [
        review for review in reviews
        if review["event_id"] in event_ids
        and review["taxonomy_version"] == taxonomy["version"]
    ]

    assessed_events = {
        review["event_id"] for review in selected_reviews
    }

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Consolidated accidents",
        len(selected)
    )

    col2.metric(
        "Supporting source reports",
        len(supporting_reports)
    )

    col3.metric(
        "HFACS reviews",
        len(selected_reviews)
    )

    col4.metric(
        "Accidents with HFACS reviews",
        len(assessed_events)
    )

    st.divider()

    show_casualty_summary(selected)

    st.divider()

    col1, col2 = st.columns(2)

    with col1:

        show_distribution(
            "Accidents by category",
            accident_distribution(
                selected,
                "accident_category"
            ),
            "Category"
        )

        show_distribution(
            "Accidents by district",
            accident_distribution(
                selected,
                "district"
            ),
            "District"
        )

    with col2:

        show_distribution(
            "Accidents by type",
            accident_distribution(
                selected,
                "accident_type"
            ),
            "Accident type"
        )

        show_distribution(
            "Monthly accident distribution",
            monthly_distribution(selected),
            "Month"
        )

    st.divider()

    st.subheader("HFACS factor analysis")

    col1, col2 = st.columns(2)

    mode = col1.selectbox(
        "Assessment source",
        ["individual", "independent_expert"],
        format_func=lambda value: (
            "Individual researcher"
            if value == "individual"
            else "Independent experts"
        ),
        key="analytics_mode"
    )

    status_labels = {
        "supported": "Supported",
        "hypothesis": "Hypothesis",
        "reported_unverified": "Reported but unverified",
        "contradicted": "Contradicted",
        "assessed_absent": "Assessed absent",
        "insufficient_information": "Insufficient information",
        "not_applicable": "Not applicable"
    }

    status = col2.selectbox(
        "Evidence status",
        list(status_labels),
        format_func=lambda value: status_labels[value],
        key="analytics_evidence_status"
    )

    mode_reviews = [
        review for review in selected_reviews
        if review["assessment_mode"] == mode
    ]

    categories = {
        category["id"]: category
        for category in taxonomy["categories"]
    }

    frequencies = build_factor_frequencies(
        mode_reviews,
        categories,
        status
    )

    st.caption(
        f"Evidence status: {status_labels[status]}. "
        "Counts represent recorded judgments, not "
        "estimated causal effects or risk ratios."
    )

    if frequencies:

        frame = pd.DataFrame(frequencies)

        st.bar_chart(
            frame,
            x="Factor ID",
            y="Distinct accidents",
            horizontal=True
        )

        st.dataframe(frame, hide_index=True)

    else:

        st.info(
            "No factor judgments match these selections."
        )

    st.subheader("Evidence-status distribution")

    status_counts = Counter(
        assessment["evidence_status"]
        for review in mode_reviews
        for assessment in review["assessments"]
    )

    st.dataframe([
        {
            "Evidence status": label,
            "Recorded judgments": status_counts[code]
        }
        for code, label in status_labels.items()
    ], hide_index=True)

    st.caption(
        "Multiple evaluators can assess the same factor. "
        "Judgment counts are therefore distinct from "
        "accident counts. Unassessed factors remain missing."
    )