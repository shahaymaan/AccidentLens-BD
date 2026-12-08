import streamlit as st

from api_client import APIError
from consolidation import event_label
from linkage import show_mention


def format_casualty(count, qualifier):

    if count is None:
        return "Unknown"

    if qualifier == "minimum":
        return f"At least {count}"

    return str(count)


def show_database(api_key, retrieve_all):

    st.header("Accident Database")

    st.write(
        "Explore consolidated accident events and "
        "their supporting source reports."
    )

    st.info(
        "Each consolidated event represents one accident. "
        "Multiple supporting reports are not counted "
        "as separate accidents."
    )

    try:

        events = retrieve_all("/events")
        reports = retrieve_all("/reports")

    except APIError as error:

        st.error(str(error))
        return

    reviewed_events = [
        event for event in events
        if event["verification_status"] == "reviewed"
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Reviewed accident events",
        len(reviewed_events)
    )

    col2.metric(
        "Registered source reports",
        len(reports)
    )

    col3.metric(
        "Linked mentions",
        sum(
            report["event_id"] is not None
            for report in reports
        )
    )

    if not reviewed_events:

        st.info(
            "No reviewed accident events are available."
        )

        return

    st.subheader("Filter accident records")

    districts = sorted({
        event["accident"]["district"]
        for event in reviewed_events
        if event["accident"]["district"] is not None
    })

    col1, col2 = st.columns(2)

    category_filter = col1.selectbox(
        "Accident category",
        options=[
            "All categories",
            "Road",
            "Railway",
            "Level Crossing"
        ],
        key="database_category"
    )

    district_filter = col2.selectbox(
        "District",
        options=["All districts"] + districts,
        key="database_district"
    )

    search = st.text_input(
        "Search accident records",
        placeholder="Location, district or event ID",
        key="database_search"
    ).strip().casefold()

    filtered_events = []

    for event in reviewed_events:

        accident = event["accident"]

        if (
            category_filter != "All categories"
            and accident["accident_category"] != category_filter
        ):
            continue

        if (
            district_filter != "All districts"
            and accident["district"] != district_filter
        ):
            continue

        searchable_text = " ".join([
            event["event_id"],
            accident.get("location") or "",
            accident.get("district") or ""
        ]).casefold()

        if search and search not in searchable_text:
            continue

        filtered_events.append(event)

    st.subheader("Consolidated accident records")

    st.caption(
        f"Showing {len(filtered_events)} of "
        f"{len(reviewed_events)} reviewed accident events."
    )

    if not filtered_events:

        st.warning(
            "No accident events match the selected filters."
        )

        return

    rows = []

    for event in filtered_events:

        accident = event["accident"]

        rows.append({
            "Event ID": event["event_id"],
            "Date": accident["accident_date"],
            "Time": accident["accident_time"],
            "District": accident["district"],
            "Location": accident["location"],
            "Category": accident["accident_category"],
            "Accident type": accident["accident_type"],
            "Fatalities": format_casualty(
                accident["fatalities"],
                accident["fatality_qualifier"]
            ),
            "Injuries": format_casualty(
                accident["injuries"],
                accident["injury_qualifier"]
            ),
            "Supporting reports":
                event["supporting_report_count"],
            "Linked mentions":
                event["linked_mention_count"]
        })

    st.dataframe(
        rows,
        hide_index=True
    )

    st.caption(
        "Unknown casualty counts are not treated as zero. "
        "Minimum counts are displayed as 'At least'."
    )

    st.divider()

    st.subheader("Inspect an individual accident event")

    events_by_id = {
        event["event_id"]: event
        for event in filtered_events
    }

    selected_event_id = st.selectbox(
        "Select accident event",
        options=list(events_by_id),
        format_func=lambda value: event_label(
            events_by_id[value]
        ),
        index=None,
        key="database_selected_event"
    )

    if selected_event_id is None:
        return

    event = events_by_id[selected_event_id]

    accident = event["accident"]

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Fatalities",
        format_casualty(
            accident["fatalities"],
            accident["fatality_qualifier"]
        )
    )

    col2.metric(
        "Injuries",
        format_casualty(
            accident["injuries"],
            accident["injury_qualifier"]
        )
    )

    col3.metric(
        "Supporting reports",
        event["supporting_report_count"]
    )

    st.write("Event ID:", event["event_id"])

    st.write(
        "Verification status:",
        event["verification_status"]
    )

    with st.expander(
        "Consolidated accident attributes",
        expanded=True
    ):

        st.json(accident)

    st.markdown("**Researcher conflict notes**")

    st.write(
        event["conflict_notes"]
        or "No conflict notes recorded."
    )

    supporting_mentions = [
        report for report in reports
        if report["event_id"] == selected_event_id
    ]

    st.subheader("Supporting source mentions")

    st.caption(
        f"{len(supporting_mentions)} linked mentions "
        "for this accident event."
    )

    for report in supporting_mentions:

        with st.expander(
            report["source"]
            + " | "
            + report["mention_id"]
        ):

            st.write(
                "Publication date:",
                report["publication_date"] or "Unknown"
            )

            st.write(
                "Article language:",
                report["language"]
            )

            st.write(
                "Annotation status:",
                report["annotation_status"]
            )

            show_mention(report)

    st.caption(
        "Original source information is retained "
        "independently of consolidated event attributes."
    )