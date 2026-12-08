import streamlit as st

from api_client import api_request, APIError


def mention_label(mention):

    accident = mention["accident"]

    return (
        f"{mention['mention_id']} | "
        f"{accident.get('accident_date') or 'Unknown date'} | "
        f"{accident.get('district') or 'Unknown district'} | "
        f"{mention['source']} | "
        f"{mention['annotation_status']}"
    )


def show_mention(mention):

    st.write("Mention ID:", mention["mention_id"])

    st.write("Source:", mention["source"])

    st.write("Original URL:", mention["source_url"])

    st.write(
        "Assigned event:",
        mention["event_id"] or "Not assigned"
    )

    st.json(mention["accident"])


def show_linkage(api_key, retrieve_all):

    st.header("Record Linkage and Explainable AI")

    st.write(
        "Compare registered accident mentions using "
        "the trained logistic regression model."
    )

    st.info(
        "The model provides decision support only. "
        "A matching score does not automatically "
        "merge reports or establish accident identity."
    )

    try:

        reports = retrieve_all("/reports")

    except APIError as error:

        st.error(str(error))
        return

    pending = [
        report for report in reports
        if report["annotation_status"] == "pending"
        and report["event_id"] is None
    ]

    col1, col2 = st.columns(2)

    col1.metric("Registered mentions", len(reports))

    col2.metric("Pending mentions", len(pending))

    if not pending:

        st.info(
            "No pending accident mentions are available "
            "for record linkage."
        )

        return

    reports_by_id = {
        report["mention_id"]: report
        for report in reports
    }

    mention_a_id = st.selectbox(
        "Select pending accident mention",
        options=[
            report["mention_id"]
            for report in pending
        ],
        format_func=lambda value: mention_label(
            reports_by_id[value]
        ),
        index=None,
        key="linkage_mention_a"
    )

    if mention_a_id is None:
        return

    comparison_ids = [
        report["mention_id"]
        for report in reports
        if report["mention_id"] != mention_a_id
    ]

    if not comparison_ids:

        st.info(
            "No other registered mentions are "
            "available for comparison."
        )

        return

    mention_b_id = st.selectbox(
        "Select comparison mention",
        options=comparison_ids,
        format_func=lambda value: mention_label(
            reports_by_id[value]
        ),
        index=None,
        key=f"linkage_mention_b_{mention_a_id}"
    )

    if mention_b_id is None:
        return

    mention_a = reports_by_id[mention_a_id]
    mention_b = reports_by_id[mention_b_id]

    st.subheader("Selected accident mentions")

    col1, col2 = st.columns(2)

    with col1:

        with st.expander(
            "Pending mention", expanded=True
        ):

            show_mention(mention_a)

    with col2:

        with st.expander(
            "Comparison mention", expanded=True
        ):

            show_mention(mention_b)

    st.caption(
        "The trained linkage model uses a two-day "
        "candidate window. Missing essential features "
        "may prevent model-based comparison."
    )

    if st.button(
        "Compare accident mentions",
        type="primary"
    ):

        st.session_state.pop(
            "linkage_result", None
        )

        try:

            with st.spinner(
                "Generating features and matching score..."
            ):

                result = api_request(
                    "POST",
                    "/linkage/compare",
                    api_key=api_key,
                    payload={
                        "mention_a": mention_a["accident"],
                        "mention_b": mention_b["accident"]
                    }
                )

            st.session_state["linkage_result"] = {
                "mention_a_id": mention_a_id,
                "mention_b_id": mention_b_id,
                "result": result
            }

        except APIError as error:

            st.error(str(error))

    saved = st.session_state.get("linkage_result")

    if saved is None:
        return

    if (
        saved["mention_a_id"] != mention_a_id
        or saved["mention_b_id"] != mention_b_id
    ):
        return

    result = saved["result"]
    linkage = result["linkage"]

    st.divider()

    st.subheader("Record linkage result")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Matching score",
        f"{linkage['matching_score']:.6f}"
    )

    col2.metric(
        "Decision threshold",
        f"{linkage['threshold']:.2f}"
    )

    col3.metric(
        "Model version",
        linkage["model_version"]
    )

    st.progress(
        float(linkage["matching_score"])
    )

    if linkage["prediction"] == 1:

        st.success(
            "Potential match — researcher review required."
        )

    else:

        st.warning(
            "Below matching threshold — "
            "researcher review still required."
        )

    st.write(
        "Model recommendation:",
        linkage["recommendation"]
    )

    st.caption(
        "The matching score is not a calibrated "
        "probability of accident identity."
    )

    with st.expander("Original pairwise features"):

        feature_rows = [
            {
                "Feature": feature,
                "Value": value
            }
            for feature, value in result["features"].items()
        ]

        st.dataframe(
            feature_rows,
            hide_index=True
        )

    st.subheader("Explainable AI")

    st.write(
        "The logistic regression prediction can be "
        "decomposed into an intercept and individual "
        "feature contributions to the matching log-odds."
    )

    contributions = linkage["contributions"]

    ordered = sorted(
        contributions,
        key=lambda item: abs(item["contribution"]),
        reverse=True
    )

    chart_rows = [
        {
            "Feature": item["feature"],
            "Log-odds contribution": item["contribution"],
            "Direction": (
                "Supports match"
                if item["contribution"] > 0
                else "Opposes match"
                if item["contribution"] < 0
                else "Neutral"
            )
        }
        for item in ordered
    ]

    if chart_rows:

        st.bar_chart(
            chart_rows,
            x="Feature",
            y="Log-odds contribution",
            color="Direction",
            horizontal=True
        )

    st.dataframe(
        ordered,
        hide_index=True
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Intercept",
        f"{linkage['intercept']:.4f}"
    )

    col2.metric(
        "Total log-odds",
        f"{linkage['log_odds']:.4f}"
    )

    st.caption(
        "Positive contributions increase the matching "
        "log-odds; negative contributions decrease them. "
        "These are model explanations, not accident "
        "causal factors."
    )

    st.warning(
        "No accident records have been merged. "
        "Event assignment requires explicit "
        "researcher confirmation."
    )