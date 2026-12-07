import streamlit as st

from api_client import api_request, APIError

from linkage import mention_label, show_mention

from review import (
    optional_text,
    parse_count,
    validate_accident,
    split_lines
)


def display_value(value):

    return "" if value is None else str(value)


def event_label(event):

    accident = event["accident"]

    return (
        f"{event['event_id']} | "
        f"{accident.get('accident_date') or 'Unknown date'} | "
        f"{accident.get('district') or 'Unknown district'} | "
        f"{accident.get('location') or 'Unknown location'} | "
        f"{event['supporting_report_count']} reports"
    )


def submit_consolidation(api_key, endpoint, payload, action):

    try:

        with st.spinner("Saving researcher-confirmed decision..."):

            result = api_request(
                "POST",
                endpoint,
                api_key=api_key,
                payload=payload
            )

        st.session_state["consolidation_receipt"] = {
            "action": action,
            "result": result
        }

        st.session_state.pop("linkage_result", None)

        st.rerun()

    except APIError as error:

        st.error(str(error))


def show_consolidation_receipt(receipt):

    result = receipt["result"]

    st.success(receipt["action"])

    st.write("Event ID:", result["event_id"])

    st.write(
        "Verification status:",
        result["verification_status"]
    )

    st.write("Assigned mention IDs:")

    for mention_id in result["mention_ids"]:

        st.code(mention_id)

    if st.button(
        "Start another consolidation",
        key="clear_consolidation_receipt"
    ):

        st.session_state.pop(
            "consolidation_receipt", None
        )

        st.rerun()


def show_existing_event_form(
    api_key,
    mention,
    events,
    reports
):

    reviewed_events = [
        event for event in events
        if event["verification_status"] == "reviewed"
    ]

    if not reviewed_events:

        st.info(
            "No reviewed accident events are available."
        )

        return

    events_by_id = {
        event["event_id"]: event
        for event in reviewed_events
    }

    mention_id = mention["mention_id"]

    event_id = st.selectbox(
        "Select existing accident event",
        options=list(events_by_id),
        format_func=lambda value: event_label(
            events_by_id[value]
        ),
        index=None,
        key=f"consolidation_event_{mention_id}"
    )

    if event_id is None:
        return

    event = events_by_id[event_id]

    st.subheader("Review existing consolidated event")

    col1, col2 = st.columns(2)

    col1.metric(
        "Supporting reports",
        event["supporting_report_count"]
    )

    col2.metric(
        "Linked mentions",
        event["linked_mention_count"]
    )

    st.json(event["accident"])

    st.write(
        "Existing conflict notes:",
        event["conflict_notes"] or "None recorded"
    )

    supporting_mentions = [
        report for report in reports
        if report["event_id"] == event_id
    ]

    with st.expander("Existing supporting source mentions"):

        for report in supporting_mentions:

            st.markdown("**" + report["source"] + "**")

            show_mention(report)

            st.divider()

    st.warning(
        "Linking an additional report does not "
        "automatically change the existing consolidated "
        "accident attributes or casualty counts."
    )

    form_key = (
        f"link_event_{mention_id}_{event_id}"
    )

    with st.form(form_key):

        review_notes = st.text_area(
            "Researcher justification",
            placeholder=(
                "Explain why the pending mention "
                "describes the same accident. "
                "Document any differences between sources."
            ),
            max_chars=5000
        )

        confirmed = st.checkbox(
            "I have reviewed the supporting evidence "
            "and confirm that this mention describes "
            "the selected existing accident."
        )

        submitted = st.form_submit_button(
            "Link mention to existing event",
            type="primary"
        )

    if not submitted:
        return

    if not confirmed:

        st.error("Researcher confirmation is required.")

        return

    notes = optional_text(review_notes)

    if notes is None:

        st.error("Researcher justification is required.")

        return

    payload = {
        "event_id": event_id,
        "mention_ids": [mention_id],
        "review_notes": notes,
        "confirmed": True
    }

    submit_consolidation(
        api_key,
        "/events/link",
        payload,
        "Accident mention linked successfully."
    )


def show_new_event_form(api_key, mention):

    original = mention["accident"]

    mention_id = mention["mention_id"]

    categories = [
        "Road",
        "Railway",
        "Level Crossing"
    ]

    qualifiers = [
        None,
        "reported",
        "minimum"
    ]

    original_category = original.get(
        "accident_category"
    )

    category_index = (
        categories.index(original_category)
        if original_category in categories
        else None
    )

    st.subheader("Review new consolidated accident")

    st.info(
        "The following fields are initialized from "
        "the pending source mention. Verify and correct "
        "them before creating the consolidated event."
    )

    with st.form(f"create_event_{mention_id}"):

        st.markdown("**Temporal information**")

        col1, col2 = st.columns(2)

        accident_date = col1.text_input(
            "Accident date (YYYY-MM-DD)",
            value=display_value(
                original.get("accident_date")
            )
        )

        accident_time = col2.text_input(
            "Accident time (HH:MM)",
            value=display_value(
                original.get("accident_time")
            )
        )

        st.markdown("**Spatial information**")

        col1, col2 = st.columns(2)

        division = col1.text_input(
            "Division",
            value=display_value(
                original.get("division")
            )
        )

        district = col2.text_input(
            "District",
            value=display_value(
                original.get("district")
            )
        )

        upazila = col1.text_input(
            "Upazila",
            value=display_value(
                original.get("upazila")
            )
        )

        location = col2.text_input(
            "Specific location",
            value=display_value(
                original.get("location")
            )
        )

        st.markdown("**Accident characteristics**")

        col1, col2 = st.columns(2)

        category = col1.selectbox(
            "Accident category",
            options=categories,
            index=category_index
        )

        accident_type = col2.text_input(
            "Accident type",
            value=display_value(
                original.get("accident_type")
            )
        )

        vehicle_types = st.text_area(
            "Vehicle types (one per line)",
            value="\n".join(
                original.get("vehicle_types") or []
            )
        )

        st.markdown("**Casualty information**")

        st.caption(
            "Blank means unknown. Zero means "
            "explicitly reported zero casualties."
        )

        col1, col2 = st.columns(2)

        fatalities = col1.text_input(
            "Fatalities",
            value=display_value(
                original.get("fatalities")
            )
        )

        injuries = col2.text_input(
            "Injuries",
            value=display_value(
                original.get("injuries")
            )
        )

        fatality_qualifier = col1.selectbox(
            "Fatality qualifier",
            options=qualifiers,
            index=qualifiers.index(
                original.get("fatality_qualifier")
            ),
            format_func=lambda value: (
                value if value is not None else "Unknown"
            )
        )

        injury_qualifier = col2.selectbox(
            "Injury qualifier",
            options=qualifiers,
            index=qualifiers.index(
                original.get("injury_qualifier")
            ),
            format_func=lambda value: (
                value if value is not None else "Unknown"
            )
        )

        st.markdown("**Researcher documentation**")

        conflict_notes = st.text_area(
            "Conflict notes and uncertainties",
            placeholder=(
                "Document any conflicting information, "
                "unresolved uncertainties or reasons "
                "for selecting particular values."
            )
        )

        confirmed = st.checkbox(
            "I confirm that this is a separate accident "
            "event and have reviewed its consolidated "
            "attributes against the available evidence."
        )

        submitted = st.form_submit_button(
            "Create consolidated accident event",
            type="primary"
        )

    if not submitted:
        return

    if not confirmed:

        st.error("Researcher confirmation is required.")

        return

    try:

        if category is None:

            raise ValueError(
                "An accident category must be selected."
            )

        accident = {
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
            "injury_qualifier": injury_qualifier
        }

        validate_accident({
            **original,
            **accident
        })

    except ValueError as error:

        st.error(str(error))

        return

    payload = {
        "mention_ids": [mention_id],
        "accident": accident,
        "conflict_notes": optional_text(conflict_notes),
        "confirmed": True
    }

    submit_consolidation(
        api_key,
        "/events/create",
        payload,
        "Consolidated accident event created successfully."
    )


def show_consolidation(api_key, retrieve_all):

    st.divider()

    st.header("Human-confirmed event consolidation")

    st.info(
        "Event creation and assignment require "
        "researcher confirmation. The ML matching "
        "score is advisory and does not automatically "
        "modify the accident database."
    )

    receipt = st.session_state.get(
        "consolidation_receipt"
    )

    if receipt is not None:

        show_consolidation_receipt(receipt)

        return

    try:

        reports = retrieve_all("/reports")

        events = retrieve_all("/events")

    except APIError as error:

        st.error(str(error))

        return

    pending = [
        report for report in reports
        if report["annotation_status"] == "pending"
        and report["event_id"] is None
    ]

    if not pending:

        st.info(
            "No pending accident mentions are available "
            "for event consolidation."
        )

        return

    pending_by_id = {
        report["mention_id"]: report
        for report in pending
    }

    mention_id = st.selectbox(
        "Select pending mention for consolidation",
        options=list(pending_by_id),
        format_func=lambda value: mention_label(
            pending_by_id[value]
        ),
        index=None,
        key="consolidation_mention"
    )

    if mention_id is None:
        return

    mention = pending_by_id[mention_id]

    with st.expander(
        "Review selected source mention",
        expanded=True
    ):

        show_mention(mention)

    action = st.radio(
        "Researcher consolidation decision",
        options=[
            "Link to an existing accident event",
            "Create a new accident event"
        ],
        index=None,
        key=f"consolidation_action_{mention_id}"
    )

    if action == "Link to an existing accident event":

        show_existing_event_form(
            api_key,
            mention,
            events,
            reports
        )

    elif action == "Create a new accident event":

        show_new_event_form(
            api_key,
            mention
        )