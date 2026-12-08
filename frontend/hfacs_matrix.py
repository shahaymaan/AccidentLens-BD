import pandas as pd
import streamlit as st


STATUS_CODES = {
    "supported": "SUP",
    "hypothesis": "HYP",
    "reported_unverified": "RUV",
    "contradicted": "CON",
    "assessed_absent": "ABS",
    "insufficient_information": "INS",
    "not_applicable": "N/A"
}


STATUS_COLORS = {
    "SUP": "#216b51",
    "HYP": "#956719",
    "RUV": "#8455a6",
    "CON": "#a63d45",
    "ABS": "#486374",
    "INS": "#365d98",
    "N/A": "#555555"
}


def build_assessment_matrix(events, completed, categories):

    factor_ids = [
        category["id"]
        for category in categories
    ]

    rows = []

    for event in events:

        event_id = event["event_id"]

        review = completed.get(event_id)

        row = {
            "Event ID": event_id,
            "Location": event["accident"].get("location"),
            "Category": event["accident"]["accident_category"],
            "Status": "Completed" if review else "Pending"
        }

        for factor_id in factor_ids:

            row[factor_id] = "—"

        if review:

            for assessment in review["assessments"]:

                factor_id = assessment["factor_id"]

                if factor_id in factor_ids:

                    row[factor_id] = STATUS_CODES[
                        assessment["evidence_status"]
                    ]

        rows.append(row)

    return pd.DataFrame(rows)


def color_status(value):

    color = STATUS_COLORS.get(value)

    if color:

        return (
            f"background-color: {color}; "
            "color: white"
        )

    return ""


def show_assessment_matrix(events, completed, taxonomy):

    st.subheader("My HFACS assessment matrix")

    st.caption(
        "Review your classifications across accident cases. "
        "Blank cells represent unassessed factors, not absence."
    )

    categories = sorted(
        taxonomy["categories"],
        key=lambda item: (
            item["level"],
            item["id"]
        )
    )

    level = st.selectbox(
        "Matrix HFACS level",
        ["All levels", 1, 2, 3, 4, 5],
        key="native_matrix_level"
    )

    if level != "All levels":

        categories = [
            category for category in categories
            if category["level"] == level
        ]

    category_filter = st.selectbox(
        "Matrix accident category",
        [
            "All categories",
            "Road",
            "Railway",
            "Level Crossing"
        ],
        key="native_matrix_category"
    )

    filtered_events = [
        event for event in events
        if (
            category_filter == "All categories"
            or event["accident"]["accident_category"]
            == category_filter
        )
    ]

    if not filtered_events:

        st.info("No cases match the matrix filters.")

        return

    # Do not combine incompatible taxonomy versions
    compatible = {
        event_id: review
        for event_id, review in completed.items()
        if review["taxonomy_version"] == taxonomy["version"]
    }

    if len(compatible) != len(completed):

        st.warning(
            "Assessments from other taxonomy versions "
            "are excluded from this matrix."
        )

    matrix = build_assessment_matrix(
        filtered_events,
        compatible,
        categories
    )

    factors = [
        category["id"]
        for category in categories
    ]

    styled = matrix.style.apply(
        lambda column: column.map(color_status),
        subset=factors
    )

    st.dataframe(
        styled,
        hide_index=True
    )

    st.caption(
        "SUP: Supported | HYP: Hypothesis | "
        "RUV: Reported but unverified | "
        "CON: Contradicted | ABS: Assessed absent | "
        "INS: Insufficient information | "
        "N/A: Not applicable | —: Unassessed"
    )

    with st.expander("HFACS category definitions"):

        st.dataframe([
            {
                "Factor ID": category["id"],
                "Category": category["name"],
                "Level": category["level"],
                "Definition": category["definition"]
            }
            for category in categories
        ], hide_index=True)

    st.download_button(
        "Download my assessment matrix",
        data=matrix.to_csv(index=False).encode("utf-8-sig"),
        file_name="AccidentLens_HFACS_Assessment_Matrix.csv",
        mime="text/csv",
        key="native_matrix_download"
    )