from collections import Counter, defaultdict
from itertools import combinations

import streamlit as st

from api_client import api_request, APIError
from consolidation import event_label


def build_rating_units(reviews, factor_ids):

    units = defaultdict(dict)

    allowed = set(factor_ids)

    for review in reviews:

        if review["assessment_mode"] != "independent_expert":
            continue

        for assessment in review["assessments"]:

            factor_id = assessment["factor_id"]

            if factor_id not in allowed:
                continue

            unit = (review["event_id"], factor_id)

            units[unit][review["evaluator_id"]] = (
                assessment["evidence_status"]
            )

    return dict(units)


def calculate_agreement(units):

    margins = Counter()

    observed_disagreement = 0.0

    comparable_units = 0
    total_pairs = 0
    matching_pairs = 0

    for ratings in units.values():

        values = list(ratings.values())

        m = len(values)

        if m < 2:
            continue

        comparable_units += 1

        counts = Counter(values)

        margins.update(values)

        observed_disagreement += (
            m * m
            - sum(count * count for count in counts.values())
        ) / (m - 1)

        for first, second in combinations(values, 2):

            total_pairs += 1

            if first == second:

                matching_pairs += 1

    n = sum(margins.values())

    alpha = None
    do = None
    de = None

    if n >= 2:

        do = observed_disagreement / n

        de = (
            n * n
            - sum(count * count for count in margins.values())
        ) / (n * (n - 1))

        if de > 0:

            alpha = 1 - do / de

    percentage = (
        matching_pairs / total_pairs * 100
        if total_pairs
        else None
    )

    return {
        "alpha": alpha,
        "percentage_agreement": percentage,
        "assessed_units": len(units),
        "comparable_units": comparable_units,
        "single_rater_units": len(units) - comparable_units,
        "pairable_ratings": n,
        "total_pairs": total_pairs,
        "matching_pairs": matching_pairs,
        "observed_disagreement": do,
        "expected_disagreement": de
    }


def display_number(value, digits=3):

    if value is None:

        return "Not estimable"

    return f"{value:.{digits}f}"


def show_expert_agreement(api_key, retrieve_all):

    st.header("Expert Agreement Analysis")

    st.warning(
        "Research coordinator view. Independent evaluators "
        "should not consult these results before submitting "
        "their own assessments."
    )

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

        reviews = [
            review for review in retrieve_all("/hfacs/reviews")
            if review["assessment_mode"] == "independent_expert"
            and review["taxonomy_version"] == taxonomy["version"]
        ]

    except APIError as error:

        st.error(f"Unable to retrieve agreement data: {error}")

        return

    if not reviews:

        st.info("No independent expert assessments are available.")

        return

    categories = sorted(
        taxonomy["categories"],
        key=lambda item: (item["level"], item["id"])
    )

    factor_ids = [
        category["id"] for category in categories
    ]

    accident_category = st.selectbox(
        "Accident category",
        ["All categories", "Road", "Railway", "Level Crossing"],
        key="agreement_category"
    )

    selected_events = [
        event for event in events
        if accident_category == "All categories"
        or event["accident"]["accident_category"] == accident_category
    ]

    if not selected_events:

        st.info("No accidents match the selected category.")

        return

    events_by_id = {
        event["event_id"]: event
        for event in selected_events
    }

    selected_reviews = [
        review for review in reviews
        if review["event_id"] in events_by_id
    ]

    evaluators = sorted({
        review["evaluator_id"]
        for review in selected_reviews
    })

    units = build_rating_units(
        selected_reviews,
        factor_ids
    )

    result = calculate_agreement(units)

    st.subheader("Overall inter-rater agreement")

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Independent evaluators",
        len(evaluators)
    )

    col2.metric(
        "Comparable units",
        result["comparable_units"]
    )

    percentage = result["percentage_agreement"]

    col3.metric(
        "Exact agreement",
        f"{percentage:.2f}%"
        if percentage is not None
        else "Not estimable"
    )

    col4.metric(
        "Krippendorff's alpha",
        display_number(result["alpha"])
    )

    st.caption(
        "Nominal alpha uses explicit evidence-status judgments. "
        "Unassessed factors are missing values. "
        "Confidence levels are not used as statistical weights."
    )

    if result["comparable_units"] < 20:

        st.warning(
            "Very limited comparable observations. "
            "Interpret these estimates as exploratory, "
            "not evidence of scientific reliability."
        )

    st.subheader("Assessment coverage")

    total_units = len(selected_events) * len(factor_ids)

    st.dataframe([
        {
            "Indicator": "Available accident-factor units",
            "Count": total_units
        },
        {
            "Indicator": "Units assessed by at least one expert",
            "Count": result["assessed_units"]
        },
        {
            "Indicator": "Units assessed by at least two experts",
            "Count": result["comparable_units"]
        },
        {
            "Indicator": "Units assessed by only one expert",
            "Count": result["single_rater_units"]
        },
        {
            "Indicator": "Entirely unassessed units",
            "Count": total_units - result["assessed_units"]
        }
    ], hide_index=True)

    progress_rows = []

    for evaluator in evaluators:

        own = [
            review for review in selected_reviews
            if review["evaluator_id"] == evaluator
        ]

        completed = len({
            review["event_id"] for review in own
        })

        progress_rows.append({
            "Evaluator ID": evaluator,
            "Completed accidents": completed,
            "Available accidents": len(selected_events),
            "Completion (%)": round(
                completed / len(selected_events) * 100,
                2
            ),
            "Factor judgments": sum(
                len(review["assessments"]) for review in own
            )
        })

    if progress_rows:

        st.dataframe(progress_rows, hide_index=True)

    st.subheader("Agreement by HFACS level")

    level_rows = []

    for level in range(1, 6):

        ids = {
            category["id"] for category in categories
            if category["level"] == level
        }

        subset = {
            unit: ratings
            for unit, ratings in units.items()
            if unit[1] in ids
        }

        summary = calculate_agreement(subset)

        level_rows.append({
            "HFACS level": level,
            "Assessed units": summary["assessed_units"],
            "Comparable units": summary["comparable_units"],
            "Exact agreement (%)": display_number(
                summary["percentage_agreement"], 2
            ),
            "Krippendorff's alpha": display_number(
                summary["alpha"]
            )
        })

    st.dataframe(level_rows, hide_index=True)

    st.subheader("Case-specific expert comparison")

    event_id = st.selectbox(
        "Select accident",
        list(events_by_id),
        format_func=lambda value: event_label(
            events_by_id[value]
        ),
        key="agreement_event"
    )

    rows = []

    for category in categories:

        factor_id = category["id"]

        ratings = units.get(
            (event_id, factor_id),
            {}
        )

        values = list(ratings.values())

        if len(values) == 0:

            status = "Unassessed"

        elif len(values) == 1:

            status = "Single evaluator"

        elif len(set(values)) == 1:

            status = "Agreement"

        else:

            status = "Disagreement"

        row = {
            "Factor ID": factor_id,
            "Category": category["name"]
        }

        for evaluator in evaluators:

            row[f"Evaluator: {evaluator}"] = (
                ratings.get(evaluator, "Unassessed")
                .replace("_", " ")
                .capitalize()
            )

        row["Comparison"] = status

        rows.append(row)

    show_all = st.checkbox(
        "Include entirely unassessed categories",
        value=False,
        key="agreement_show_all"
    )

    if not show_all:

        rows = [
            row for row in rows
            if row["Comparison"] != "Unassessed"
        ]

    if rows:

        st.dataframe(rows, hide_index=True)

    else:

        st.info("No factor judgments for this accident.")

    with st.expander("View statistical calculation details"):

        st.json(result)

        st.write(
            "Alpha = 1 - observed disagreement / "
            "expected disagreement."
        )

        st.caption(
            "An undefined alpha is reported as Not estimable. "
            "Perfect percentage agreement does not necessarily "
            "imply an estimable alpha. No automatic consensus "
            "classification is performed."
        )