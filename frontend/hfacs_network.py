from collections import defaultdict
from itertools import combinations
from html import escape
from math import hypot

import streamlit as st

from api_client import api_request, APIError


ELIGIBLE_STATUSES = {
    "supported": "Supported",
    "hypothesis": "Hypothesis",
    "reported_unverified": "Reported but unverified"
}


LEVEL_COLORS = {
    1: "#ab4b55",
    2: "#397e91",
    3: "#a17943",
    4: "#7065aa",
    5: "#467b62"
}


def build_factor_network(
    reviews,
    factor_ids,
    statuses,
    directed=False
):

    allowed = set(factor_ids)
    statuses = set(statuses)

    node_events = defaultdict(set)
    node_reviews = defaultdict(set)

    edge_events = defaultdict(set)
    edge_reviews = defaultdict(set)

    for review in reviews:

        event_id = review["event_id"]
        review_id = review["review_id"]

        selected = {
            assessment["factor_id"]
            for assessment in review["assessments"]
            if assessment["evidence_status"] in statuses
            and assessment["factor_id"] in allowed
        }

        for factor_id in selected:

            node_events[factor_id].add(event_id)
            node_reviews[factor_id].add(review_id)

        if directed:

            pairs = {
                (
                    relationship["source_factor_id"],
                    relationship["target_factor_id"]
                )
                for relationship in review["relationships"]
                if relationship["source_factor_id"] in selected
                and relationship["target_factor_id"] in selected
                and relationship["source_factor_id"]
                != relationship["target_factor_id"]
            }

        else:

            pairs = set(
                combinations(sorted(selected), 2)
            )

        for pair in pairs:

            edge_events[pair].add(event_id)
            edge_reviews[pair].add(review_id)

    nodes = [
        {
            "Factor ID": factor_id,
            "Accident count": len(node_events[factor_id]),
            "Review count": len(node_reviews[factor_id])
        }
        for factor_id in sorted(node_events)
    ]

    edges = [
        {
            "Source": pair[0],
            "Target": pair[1],
            "Accident count": len(edge_events[pair]),
            "Review count": len(edge_reviews[pair])
        }
        for pair in sorted(edge_events)
    ]

    return nodes, edges


def build_network_svg(nodes, edges, categories, directed):

    width = 1000
    height = 510

    positions = {}

    by_level = defaultdict(list)

    for node in nodes:

        factor_id = node["Factor ID"]
        level = categories[factor_id]["level"]

        by_level[level].append(factor_id)

    for level in range(1, 6):

        factors = sorted(by_level[level])

        for index, factor_id in enumerate(factors):

            x = 150 + (
                (index + 1) * 800 / (len(factors) + 1)
            )

            y = 55 + (5 - level) * 100

            positions[factor_id] = (x, y)

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" '
        'fill="#f3f5f7" rx="12"/>',
        '<defs><marker id="arrow" markerWidth="8" '
        'markerHeight="8" refX="7" refY="4" orient="auto">'
        '<path d="M0 0 L8 4 L0 8 Z" fill="#64748b"/>'
        '</marker></defs>'
    ]

    names = {
        5: "External factors",
        4: "Organizational",
        3: "Supervision",
        2: "Preconditions",
        1: "Unsafe acts"
    }

    for level in range(5, 0, -1):

        y = 55 + (5 - level) * 100

        parts.append(
            f'<line x1="150" y1="{y}" x2="975" y2="{y}" '
            'stroke="#d5dbe2" stroke-dasharray="4 5"/>'
        )

        parts.append(
            f'<text x="15" y="{y - 4}" font-size="14" '
            f'font-family="Arial" fill="#334155">'
            f'Level {level}</text>'
        )

        parts.append(
            f'<text x="15" y="{y + 13}" font-size="11" '
            f'font-family="Arial" fill="#64748b">'
            f'{names[level]}</text>'
        )

    pairs = {
        (edge["Source"], edge["Target"])
        for edge in edges
    }

    for edge in edges:

        source = edge["Source"]
        target = edge["Target"]

        x1, y1 = positions[source]
        x2, y2 = positions[target]

        dx = x2 - x1
        dy = y2 - y1

        distance = hypot(dx, dy)

        if distance == 0:
            continue

        ux = dx / distance
        uy = dy / distance

        offset = (
            8 if directed and (target, source) in pairs
            else 0
        )

        sx = x1 + ux * 25 - uy * offset
        sy = y1 + uy * 25 + ux * offset

        tx = x2 - ux * 29 - uy * offset
        ty = y2 - uy * 29 + ux * offset

        stroke = min(7, 1 + edge["Accident count"])

        marker = (
            ' marker-end="url(#arrow)"'
            if directed else ""
        )

        dash = ' stroke-dasharray="6 3"' if directed else ""

        parts.append(
            f'<line x1="{sx}" y1="{sy}" '
            f'x2="{tx}" y2="{ty}" '
            f'stroke="#64748b" stroke-width="{stroke}" '
            f'opacity="0.75"{marker}{dash}/>'
        )

    for node in nodes:

        factor_id = node["Factor ID"]

        x, y = positions[factor_id]

        category = categories[factor_id]

        color = LEVEL_COLORS[category["level"]]

        label = escape(
            factor_id + " - " + category["name"]
        )

        parts.append(
            f'<circle cx="{x}" cy="{y}" r="24" '
            f'fill="{color}" stroke="white" stroke-width="2">'
            f'<title>{label}</title></circle>'
        )

        parts.append(
            f'<text x="{x}" y="{y + 4}" '
            'font-family="Arial" font-size="12" '
            'text-anchor="middle" fill="white" '
            f'font-weight="bold">{escape(factor_id)}</text>'
        )

        parts.append(
            f'<text x="{x}" y="{y + 39}" '
            'font-family="Arial" font-size="11" '
            'text-anchor="middle" fill="#334155">'
            f'{node["Accident count"]} case(s)</text>'
        )

    parts.append("</svg>")

    return "".join(parts)


def show_factor_network(api_key, retrieve_all):

    st.header("HFACS Factor Networks")

    st.info(
        "Explore reported and hypothesized factor associations. "
        "Network links do not establish accident causation."
    )

    try:

        taxonomy = api_request(
            "GET",
            "/hfacs/taxonomy",
            api_key=api_key
        )

        events = retrieve_all("/events")
        reviews = retrieve_all("/hfacs/reviews")

    except APIError as error:

        st.error(f"Unable to retrieve network data: {error}")

        return

    categories = {
        category["id"]: category
        for category in taxonomy["categories"]
    }

    col1, col2 = st.columns(2)

    mode = col1.selectbox(
        "Assessment source",
        ["individual", "independent_expert"],
        format_func=lambda value: (
            "Individual researcher"
            if value == "individual"
            else "Independent experts"
        )
    )

    network_type = col2.selectbox(
        "Network type",
        [
            "Factor co-occurrence",
            "Proposed directional influence"
        ]
    )

    directed = (
        network_type == "Proposed directional influence"
    )

    col3, col4 = st.columns(2)

    accident_category = col3.selectbox(
        "Accident category",
        [
            "All categories",
            "Road",
            "Railway",
            "Level Crossing"
        ]
    )

    levels = col4.multiselect(
        "HFACS levels",
        [5, 4, 3, 2, 1],
        default=[5, 4, 3, 2, 1]
    )

    statuses = st.multiselect(
        "Include evidence statuses",
        list(ELIGIBLE_STATUSES),
        default=["supported", "hypothesis"],
        format_func=lambda value: ELIGIBLE_STATUSES[value]
    )

    if not statuses or not levels:

        st.info("Select at least one level and evidence status.")

        return

    if "hypothesis" in statuses:

        st.warning(
            "This network includes unverified hypotheses."
        )

    event_ids = {
        event["event_id"]
        for event in events
        if event["verification_status"] == "reviewed"
        and (
            accident_category == "All categories"
            or event["accident"]["accident_category"]
            == accident_category
        )
    }

    selected_reviews = [
        review for review in reviews
        if review["event_id"] in event_ids
        and review["assessment_mode"] == mode
        and review["taxonomy_version"] == taxonomy["version"]
    ]

    factor_ids = {
        factor_id for factor_id, category in categories.items()
        if category["level"] in levels
    }

    nodes, edges = build_factor_network(
        selected_reviews,
        factor_ids,
        statuses,
        directed
    )

    minimum = st.number_input(
        "Minimum accidents supporting a connection",
        min_value=1,
        value=1,
        step=1
    )

    edges = [
        edge for edge in edges
        if edge["Accident count"] >= minimum
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric("Eligible reviews", len(selected_reviews))
    col2.metric("Factor nodes", len(nodes))
    col3.metric("Network connections", len(edges))

    if not nodes:

        st.info("No factors match the selected filters.")

        return

    st.subheader(network_type)

    st.image(
        build_network_svg(
            nodes,
            edges,
            categories,
            directed
        ),
        width="stretch"
    )

    st.caption(
        "Node labels show distinct accident counts. "
        "Thicker connections indicate more distinct accidents. "
        "Review counts are presented separately."
    )

    st.subheader("Factor frequencies")

    node_rows = [
        {
            **node,
            "Category": categories[node["Factor ID"]]["name"],
            "HFACS level": categories[node["Factor ID"]]["level"]
        }
        for node in nodes
    ]

    st.dataframe(node_rows, hide_index=True)

    st.subheader("Connection frequencies")

    if edges:

        edge_rows = [
            {
                **edge,
                "Source category": categories[
                    edge["Source"]
                ]["name"],
                "Target category": categories[
                    edge["Target"]
                ]["name"]
            }
            for edge in edges
        ]

        st.dataframe(edge_rows, hide_index=True)

    else:

        st.info(
            "No relationships meet the selected criteria."
        )

    st.caption(
        "Co-occurrence requires both factors within the same "
        "review. Directional connections require an explicit "
        "evaluator-proposed relationship. Multiple reviews "
        "of the same accident do not increase accident counts."
    )