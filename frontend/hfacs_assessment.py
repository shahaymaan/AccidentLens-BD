from itertools import permutations

import streamlit as st

from api_client import api_request, APIError

from consolidation import event_label
from linkage import show_mention

from hfacs_manual import (
    category_sections,
    EVIDENCE_GUIDANCE,
    CONFIDENCE_GUIDANCE
)


# Human-readable evidence status labels
STATUS_LABELS = {
    "supported": "Supported",
    "hypothesis": "Hypothesis",
    "reported_unverified": "Reported but unverified",
    "contradicted": "Contradicted",
    "assessed_absent": "Assessed absent",
    "insufficient_information": "Insufficient information",
    "not_applicable": "Not applicable"
}


REFERENCE_REQUIRED = {
    "supported",
    "reported_unverified",
    "contradicted",
    "assessed_absent"
}


RELATIONSHIP_ELIGIBLE = {
    "supported",
    "hypothesis",
    "reported_unverified"
}


# Validate assessment inputs before API submission
def validate_review_inputs(
    evaluator_id,
    assessments,
    relationships,
    confirmed
):

    errors = []

    if not evaluator_id.strip():

        errors.append(
            "An evaluator ID is required."
        )

    if not assessments:

        errors.append(
            "Select at least one HFACS category."
        )

    for assessment in assessments:

        factor_id = assessment["factor_id"]

        if assessment["evidence_status"] not in STATUS_LABELS:

            errors.append(
                f"{factor_id}: Select an evidence status."
            )

        if assessment["confidence"] not in {
            "low", "medium", "high"
        }:

            errors.append(
                f"{factor_id}: Select a confidence level."
            )

        if not assessment["reasoning"].strip():

            errors.append(
                f"{factor_id}: Supporting reasoning is required."
            )

        if (
            assessment["evidence_status"]
            in REFERENCE_REQUIRED
            and not assessment["evidence_reference"]
        ):

            errors.append(
                f"{factor_id}: An evidence reference is required."
            )

    eligible_ids = {
        assessment["factor_id"]
        for assessment in assessments
        if assessment["evidence_status"]
        in RELATIONSHIP_ELIGIBLE
    }

    for relationship in relationships:

        source = relationship["source_factor_id"]
        target = relationship["target_factor_id"]

        label = f"{source} -> {target}"

        if (
            source == target
            or source not in eligible_ids
            or target not in eligible_ids
        ):

            errors.append(
                f"{label}: Invalid relationship factors."
            )

        if relationship["confidence"] not in {
            "low", "medium", "high"
        }:

            errors.append(
                f"{label}: Select a confidence level."
            )

        if not relationship["reasoning"].strip():

            errors.append(
                f"{label}: Supporting reasoning is required."
            )

    if not confirmed:

        errors.append(
            "Human confirmation is required."
        )

    return errors


# Generate possible directed relationships
def relationship_options(assessments):

    eligible_ids = [
        assessment["factor_id"]
        for assessment in assessments
        if assessment["evidence_status"]
        in RELATIONSHIP_ELIGIBLE
    ]

    return list(
        permutations(eligible_ids, 2)
    )


# Clear assessment draft and receipt
def reset_assessment(prefix):

    for key in list(st.session_state.keys()):

        if key.startswith(prefix):

            del st.session_state[key]


# Display the selected event and supporting evidence
def show_event_evidence(event, reports):

    event_id = event["event_id"]

    st.subheader("Accident information")

    st.caption(
        f"Event ID: {event_id}"
    )

    st.json(event["accident"])

    if event.get("conflict_notes"):

        st.write("**Researcher conflict notes**")

        st.write(event["conflict_notes"])

    supporting = [
        report
        for report in reports
        if report.get("event_id") == event_id
    ]

    st.subheader("Supporting source evidence")

    st.caption(
        f"{len(supporting)} linked source mentions."
    )

    if not supporting:

        st.warning(
            "No supporting source mentions are available."
        )

    for report in supporting:

        with st.expander(
            f"{report['source']} | {report['mention_id']}"
        ):

            st.caption(
                f"Publication date: "
                f"{report.get('publication_date') or 'Unknown'}"
            )

            show_mention(report)


# Retrieve and display AI-assisted suggestions
def show_suggestions(
    api_key,
    event_id,
    observations,
    taxonomy_version,
    prefix
):

    st.subheader("AI-assisted HFACS suggestions")

    st.info(
        "Suggestions are based on textual relevance, "
        "not verified contributing factors or causal "
        "probabilities. Review the evidence before "
        "classifying any category."
    )

    result_key = prefix + "suggestion_result"

    if st.button(
        "Retrieve potential HFACS factors",
        key=prefix + "suggest_button"
    ):

        st.session_state.pop(result_key, None)

        try:

            with st.spinner("Retrieving potential factors..."):

                result = api_request(
                    "POST",
                    "/hfacs/suggest",
                    api_key=api_key,
                    payload={
                        "event_id": event_id,
                        "additional_observations": observations,
                        "top_k": 5
                    }
                )

            st.session_state[result_key] = {
                "observations": observations,
                "result": result
            }

        except APIError as error:

            st.error(
                f"Unable to retrieve suggestions: {error}"
            )

    saved = st.session_state.get(result_key)

    if saved is None:

        return

    if saved["observations"] != observations:

        st.warning(
            "Observations have changed. Retrieve new "
            "suggestions to refresh the results."
        )

        return

    result = saved["result"]

    if (
        result["event_id"] != event_id
        or result["taxonomy_version"] != taxonomy_version
    ):

        st.warning(
            "The suggestions do not match the current "
            "event or taxonomy. Retrieve them again."
        )

        return

    suggestions = result["suggestions"]

    if not suggestions:

        st.info(
            "No relevant categories were retrieved. "
            "You may still select categories manually."
        )

        return

    st.caption(
        f"Retrieval method: {result['method']}"
    )

    st.dataframe([
        {
            "Factor ID": suggestion["factor_id"],
            "Category": suggestion["name"],
            "Level": suggestion["level"],
            "Relevance score": suggestion["relevance_score"]
        }
        for suggestion in suggestions
    ])

    for suggestion in suggestions:

        with st.expander(
            f"{suggestion['factor_id']} - "
            f"{suggestion['name']}"
        ):

            st.write(suggestion["definition"])

            st.markdown("**Evidence requirements**")

            st.write(
                suggestion["evidence_required"]
            )

            st.markdown("**Investigative question**")

            st.write(suggestion["question"])

    st.caption(
        "Retrieved categories are not automatically "
        "selected or stored."
    )


# Display the assessment inputs for one HFACS category
def show_factor_assessment(category, prefix):

    factor_id = category["id"]

    key = prefix + factor_id + "_"

    with st.expander(
        f"{factor_id} - {category['name']}",
        expanded=True
    ):

        st.caption(
            f"Level {category['level']} - "
            f"{category['level_name']}"
        )

        with st.expander("Category reference guidance"):

            for label, content in category_sections(
                category
            ):

                st.markdown(f"**{label}**")

                st.write(content)

        status = st.selectbox(
            "Evidence status",
            list(STATUS_LABELS),
            index=None,
            format_func=lambda value: STATUS_LABELS[value],
            key=key + "status"
        )

        if status:

            st.caption(
                EVIDENCE_GUIDANCE[
                    STATUS_LABELS[status]
                ]
            )

        confidence = st.selectbox(
            "Evaluator confidence",
            ["low", "medium", "high"],
            index=None,
            format_func=str.title,
            key=key + "confidence"
        )

        if confidence:

            st.caption(
                CONFIDENCE_GUIDANCE[
                    confidence.title()
                ]
            )

        reasoning = st.text_area(
            "Supporting reasoning",
            max_chars=5000,
            key=key + "reasoning"
        )

        reference_label = "Evidence reference"

        if status in REFERENCE_REQUIRED:

            reference_label += " (required)"

        else:

            reference_label += " (optional)"

        evidence_reference = st.text_area(
            reference_label,
            max_chars=5000,
            placeholder=(
                "Source URL, report ID, document reference "
                "or other identifiable evidence"
            ),
            key=key + "reference"
        )

    return {
        "factor_id": factor_id,
        "evidence_status": status,
        "confidence": confidence,
        "reasoning": reasoning.strip(),
        "evidence_reference": (
            evidence_reference.strip() or None
        )
    }


# Display optional proposed influence relationships
def show_relationship_assessments(
    assessments,
    categories_by_id,
    prefix
):

    st.subheader("Proposed factor relationships")

    st.caption(
        "Optional directed influence hypotheses. "
        "These relationships do not establish causation."
    )

    options = relationship_options(assessments)

    if not options:

        st.info(
            "Assess at least two factors as supported, "
            "hypothesis or reported but unverified "
            "to propose a relationship."
        )

        return []

    def pair_label(pair):

        source, target = pair

        return (
            f"{source} - {categories_by_id[source]['name']}"
            f" -> "
            f"{target} - {categories_by_id[target]['name']}"
        )

    selected = st.multiselect(
        "Select proposed influence relationships",
        options,
        format_func=pair_label,
        max_selections=100,
        key=prefix + "relationship_selection"
    )

    relationships = []

    for source, target in selected:

        key = prefix + source + "_" + target + "_"

        with st.expander(
            pair_label((source, target)),
            expanded=True
        ):

            confidence = st.selectbox(
                "Relationship confidence",
                ["low", "medium", "high"],
                index=None,
                format_func=str.title,
                key=key + "confidence"
            )

            reasoning = st.text_area(
                "Explain the proposed influence",
                max_chars=5000,
                key=key + "reasoning"
            )

        relationships.append({
            "source_factor_id": source,
            "target_factor_id": target,
            "confidence": confidence,
            "reasoning": reasoning.strip()
        })

    return relationships


# Display successful submission receipt
def show_assessment_receipt(review, prefix):

    st.success(
        "HFACS assessment successfully saved."
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Assessed factors",
        len(review["assessments"])
    )

    col2.metric(
        "Proposed relationships",
        len(review["relationships"])
    )

    st.write(
        f"**Review ID:** {review['review_id']}"
    )

    st.write(
        f"**Evaluator ID:** {review['evaluator_id']}"
    )

    st.write(
        f"**Accident ID:** {review['event_id']}"
    )

    with st.expander("Saved assessment record"):

        st.json(review)

    st.button(
        "Start another individual assessment",
        key=prefix + "reset",
        on_click=reset_assessment,
        args=(prefix,)
    )


# Main individual HFACS assessment interface
def show_hfacs_assessment(api_key, retrieve_all):

    st.header("HFACS Assessment")

    st.subheader("Individual researcher assessment")

    st.write(
        "Assess contributing factors using available "
        "accident evidence, the HFACS reference framework "
        "and your own documented judgment."
    )

    try:

        with st.spinner("Loading accident events and taxonomy..."):

            taxonomy = api_request(
                "GET",
                "/hfacs/taxonomy",
                api_key=api_key
            )

            events = retrieve_all("/events")

    except APIError as error:

        st.error(
            f"Unable to load assessment data: {error}"
        )

        return

    reviewed_events = [
        event
        for event in events
        if event["verification_status"] == "reviewed"
    ]

    if not reviewed_events:

        st.info(
            "No reviewed accident events are available. "
            "Complete accident consolidation first."
        )

        return

    events_by_id = {
        event["event_id"]: event
        for event in reviewed_events
    }

    event_id = st.selectbox(
        "Select accident event",
        list(events_by_id),
        index=None,
        format_func=lambda value: event_label(
            events_by_id[value]
        ),
        key="hfacs_assessment_event"
    )

    if event_id is None:

        return

    prefix = (
        f"hfacs_individual_{event_id}_"
        f"{taxonomy['version']}_"
    )

    receipt_key = prefix + "receipt"

    if receipt_key in st.session_state:

        show_assessment_receipt(
            st.session_state[receipt_key],
            prefix
        )

        return

    event = events_by_id[event_id]

    try:

        reports = retrieve_all("/reports")

    except APIError as error:

        st.error(
            f"Unable to load source evidence: {error}"
        )

        return

    show_event_evidence(
        event,
        reports
    )

    st.divider()

    st.subheader("Researcher information")

    evaluator_id = st.text_input(
        "Evaluator ID",
        max_chars=100,
        placeholder="Researcher-001",
        key=prefix + "evaluator"
    )

    professional_role = st.text_input(
        "Professional role (optional)",
        max_chars=200,
        key=prefix + "role"
    )

    expertise = st.text_input(
        "Area of expertise (optional)",
        max_chars=500,
        key=prefix + "expertise"
    )

    observations = st.text_area(
        "Additional researcher observations (optional)",
        max_chars=10000,
        placeholder=(
            "Add relevant observations or evidence. "
            "Clearly identify unverified hypotheses."
        ),
        key=prefix + "observations"
    )

    st.divider()

    show_suggestions(
        api_key,
        event_id,
        observations,
        taxonomy["version"],
        prefix
    )

    st.divider()

    st.subheader("Select HFACS categories")

    st.caption(
        "You may select any relevant category. "
        "AI suggestions are optional. Unselected "
        "categories will remain unassessed."
    )

    categories_by_id = {
        category["id"]: category
        for category in taxonomy["categories"]
    }

    def factor_label(factor_id):

        category = categories_by_id[factor_id]

        return (
            f"{factor_id} - {category['name']}"
        )

    selected_factors = st.multiselect(
        "HFACS factors to assess",
        list(categories_by_id),
        format_func=factor_label,
        key=prefix + "selected_factors"
    )

    if not selected_factors:

        return

    st.subheader("Individual factor assessments")

    assessments = [
        show_factor_assessment(
            categories_by_id[factor_id],
            prefix
        )
        for factor_id in selected_factors
    ]

    st.divider()

    relationships = show_relationship_assessments(
        assessments,
        categories_by_id,
        prefix
    )

    st.divider()

    st.subheader("Review and submit")

    col1, col2 = st.columns(2)

    col1.metric(
        "Selected factors",
        len(assessments)
    )

    col2.metric(
        "Proposed relationships",
        len(relationships)
    )

    confirmed = st.checkbox(
        "I consent to storing this assessment and "
        "confirm that these classifications represent "
        "my own reviewed judgment, not automatically "
        "verified accident causes.",
        key=prefix + "confirmed"
    )

    if st.button(
        "Save HFACS assessment",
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
            "evaluator_id": evaluator_id.strip(),
            "assessment_mode": "individual",
            "collection_method": "manual",
            "taxonomy_version": taxonomy["version"],
            "professional_role": (
                professional_role.strip() or None
            ),
            "expertise": expertise.strip() or None,
            "consent": True,
            "additional_observations": (
                observations.strip() or None
            ),
            "assessments": assessments,
            "relationships": relationships,
            "confirmed": True
        }

        try:

            with st.spinner("Saving HFACS assessment..."):

                saved = api_request(
                    "POST",
                    "/hfacs/reviews",
                    api_key=api_key,
                    payload=payload
                )

            st.session_state[receipt_key] = saved

            st.rerun()

        except APIError as error:

            st.error(
                f"Unable to save HFACS assessment: {error}"
            )