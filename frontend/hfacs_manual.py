import json

from html import escape

import streamlit as st

from api_client import api_request, APIError


# HFACS level identifiers
ROMAN_LEVELS = {
    5: "V",
    4: "IV",
    3: "III",
    2: "II",
    1: "I"
}


# Reference manual introduction
INTRODUCTION = (
    "The Human Factors Analysis and Classification System "
    "(HFACS) provides a structured approach to examining "
    "human, organizational, supervisory and environmental "
    "factors associated with accidents. AccidentLens BD "
    "uses a provisional five-level adaptation for road, "
    "railway and railway level crossing accidents."
)


RESEARCH_CAUTION = (
    "HFACS classifications represent evidence-based "
    "assessments or explicitly identified hypotheses. "
    "They do not independently establish accident causation. "
    "Unassessed categories must not be interpreted as absent."
)


# Evidence status coding guidance
EVIDENCE_GUIDANCE = {
    "Supported": (
        "Available evidence supports the identified factor."
    ),
    "Hypothesis": (
        "A possible factor requiring further investigation."
    ),
    "Reported but unverified": (
        "The factor is reported by a source but has not "
        "been adequately verified."
    ),
    "Contradicted": (
        "Available evidence contradicts the proposed factor."
    ),
    "Assessed absent": (
        "Adequate investigation supports the absence "
        "of the factor."
    ),
    "Insufficient information": (
        "Available evidence is inadequate to determine "
        "whether the factor was present."
    ),
    "Not applicable": (
        "The factor is not relevant to the assessed case."
    )
}


# Confidence coding guidance
CONFIDENCE_GUIDANCE = {
    "Low": (
        "Substantial uncertainty remains in the judgment."
    ),
    "Medium": (
        "The judgment has reasonable justification "
        "but important uncertainties remain."
    ),
    "High": (
        "The evaluator has strong justification "
        "for the selected evidence status."
    )
}


ASSESSMENT_INSTRUCTIONS = [
    "Review the accident description and supporting sources.",
    "Consult the relevant HFACS category definitions.",
    "Use the illustrative examples and inclusion and exclusion "
    "criteria to distinguish similar categories.",
    "The examples are hypothetical coding illustrations, "
    "not findings from actual accident investigations.",
    "Assess only categories relevant to the available evidence.",
    "Distinguish source-reported facts from personal hypotheses.",
    "Record an appropriate evidence status and confidence level.",
    "Provide supporting reasoning for every assessment.",
    "Evidence references are mandatory for supported, "
    "reported but unverified, contradicted and assessed absent "
    "judgments.",
    "Do not classify unassessed factors as absent.",
    "Complete independent expert judgments before viewing "
    "AI suggestions or other evaluators' assessments."
]


# Filter categories without modifying the taxonomy
def filter_categories(categories, level=None, search=""):

    search = search.strip().casefold()

    return [
        category
        for category in categories
        if (
            level is None
            or category["level"] == level
        )
        and (
            not search
            or search in json.dumps(
                category,
                ensure_ascii=False
            ).casefold()
        )
    ]


# Shared category guidance for web and downloadable manual
def category_sections(category):

    sections = [
        ("Definition", category["definition"])
    ]

    examples = category.get("examples", {})

    for mode in [
        "Road",
        "Railway",
        "Level Crossing"
    ]:

        if examples.get(mode):

            sections.append((
                f"{mode} example",
                examples[mode]
            ))

    if category.get("inclusion_criteria"):

        sections.append((
            "Inclusion criteria",
            category["inclusion_criteria"]
        ))

    if category.get("exclusion_criteria"):

        sections.append((
            "Exclusion criteria",
            category["exclusion_criteria"]
        ))

    sections.extend([
        (
            "Evidence requirements",
            category["evidence_required"]
        ),
        (
            "Investigative question",
            category["question"]
        )
    ])

    return sections


# Generate a printable standalone HTML reference manual
def build_manual_html(taxonomy):

    parts = [
        "<!DOCTYPE html>",
        '<html lang="en">',
        "<head>",
        '<meta charset="utf-8">',
        "<title>AccidentLens BD - HFACS Reference Manual</title>",
        """
        <style>
            body {
                font-family: Arial, sans-serif;
                max-width: 960px;
                margin: 40px auto;
                padding: 20px;
                color: #243447;
                line-height: 1.6;
            }

            h1, h2, h3 {
                color: #173b63;
            }

            h2 {
                border-bottom: 2px solid #dbe3ec;
                padding-bottom: 6px;
            }

            article {
                border: 1px solid #dbe3ec;
                border-radius: 6px;
                padding: 16px;
                margin-bottom: 16px;
                break-inside: avoid;
            }

            .notice {
                background: #f0f4f8;
                padding: 14px;
                border-left: 4px solid #527ba6;
            }

            table {
                border-collapse: collapse;
                width: 100%;
            }

            th, td {
                border: 1px solid #dbe3ec;
                text-align: left;
                padding: 8px;
            }

            @media print {
                body {
                    margin: 0;
                    max-width: none;
                }
            }
        </style>
        """,
        "</head>",
        "<body>",
        "<h1>AccidentLens BD</h1>",
        "<h2>HFACS Reference Manual</h2>",
        (
            "<p>Framework version: "
            + escape(taxonomy["version"])
            + "</p>"
        ),
        f"<p>{escape(INTRODUCTION)}</p>",
        (
            '<p class="notice">'
            + escape(RESEARCH_CAUTION)
            + "</p>"
        ),
        "<h2>Assessment procedure</h2>",
        "<ol>"
    ]

    for instruction in ASSESSMENT_INSTRUCTIONS:

        parts.append(
            f"<li>{escape(instruction)}</li>"
        )

    parts.append("</ol>")

    for heading, guidance in [
        ("Evidence status", EVIDENCE_GUIDANCE),
        ("Evaluator confidence", CONFIDENCE_GUIDANCE)
    ]:

        parts.extend([
            f"<h2>{escape(heading)}</h2>",
            "<table>",
            "<tr><th>Code</th><th>Interpretation</th></tr>"
        ])

        for label, definition in guidance.items():

            parts.append(
                f"<tr><td>{escape(label)}</td>"
                f"<td>{escape(definition)}</td></tr>"
            )

        parts.append("</table>")

    parts.append(
        "<p>Confidence refers to confidence in the "
        "selected judgment, not the probability "
        "of accident causation.</p>"
    )

    for level in sorted(ROMAN_LEVELS, reverse=True):

        categories = filter_categories(
            taxonomy["categories"],
            level=level
        )

        if not categories:

            continue

        heading = (
            f"Level {ROMAN_LEVELS[level]} - "
            f"{categories[0]['level_name']}"
        )

        parts.append(
            f"<h2>{escape(heading)}</h2>"
        )

        for category in categories:

            title = (
                f"{category['id']} - "
                f"{category['name']}"
            )

            parts.extend([
                "<article>",
                f"<h3>{escape(title)}</h3>"
            ])

            for label, content in category_sections(category):

                parts.append(
                    f"<p><strong>{escape(label)}:</strong> "
                    f"{escape(content)}</p>"
                )

            parts.append("</article>")

    parts.extend([
        "<h2>Research references</h2>",
        "<ul>"
    ])

    for reference in taxonomy.get("references", []):

        parts.append(
            f"<li>{escape(reference)}</li>"
        )

    parts.extend([
        "</ul>",
        (
            "<p>This manual is a provisional research "
            "reference and is not an independently "
            "validated assessment instrument.</p>"
        ),
        "</body>",
        "</html>"
    ])

    return "\n".join(parts)


# Display the interactive HFACS reference manual
def show_hfacs_manual(api_key):

    st.header("HFACS Reference Manual")

    st.write(INTRODUCTION)

    try:

        with st.spinner("Loading HFACS framework..."):

            taxonomy = api_request(
                "GET",
                "/hfacs/taxonomy",
                api_key=api_key
            )

    except APIError as error:

        st.error(
            f"Unable to retrieve HFACS taxonomy: {error}"
        )

        return

    categories = taxonomy["categories"]

    level_names = {
        category["level"]: category["level_name"]
        for category in categories
    }

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "HFACS levels",
        len(level_names)
    )

    col2.metric(
        "Factor categories",
        len(categories)
    )

    col3.metric(
        "Framework version",
        taxonomy["version"]
    )

    st.info(RESEARCH_CAUTION)

    st.download_button(
        label="Download printable HFACS reference manual",
        data=build_manual_html(taxonomy),
        file_name=(
            f"AccidentLens_BD_HFACS_Manual_"
            f"v{taxonomy['version']}.html"
        ),
        mime="text/html",
        key="hfacs_manual_download"
    )

    st.caption(
        "Open the downloaded HTML file in a browser. "
        "It can also be printed or saved as PDF."
    )

    st.divider()

    st.subheader("HFACS assessment procedure")

    for number, instruction in enumerate(
        ASSESSMENT_INSTRUCTIONS,
        start=1
    ):

        st.write(
            f"{number}. {instruction}"
        )

    with st.expander("Evidence status coding instructions"):

        st.table([
            {
                "Evidence status": label,
                "Interpretation": definition
            }
            for label, definition
            in EVIDENCE_GUIDANCE.items()
        ])

    with st.expander("Evaluator confidence instructions"):

        st.table([
            {
                "Confidence": label,
                "Interpretation": definition
            }
            for label, definition
            in CONFIDENCE_GUIDANCE.items()
        ])

        st.caption(
            "Confidence refers to the selected judgment, "
            "not the probability of accident causation."
        )

    st.divider()

    st.subheader("Explore the HFACS framework")

    filter_col, search_col = st.columns(2)

    with filter_col:

        selected_level = st.selectbox(
            "HFACS level",
            [None] + sorted(
                level_names,
                reverse=True
            ),
            format_func=lambda level: (
                "All levels"
                if level is None
                else (
                    f"Level {ROMAN_LEVELS[level]} - "
                    f"{level_names[level]}"
                )
            ),
            key="hfacs_manual_level"
        )

    with search_col:

        search = st.text_input(
            "Search HFACS categories",
            placeholder=(
                "Factor ID, name, definition or keyword"
            ),
            key="hfacs_manual_search"
        )

    filtered = filter_categories(
        categories,
        level=selected_level,
        search=search
    )

    st.caption(
        f"Showing {len(filtered)} "
        f"of {len(categories)} HFACS categories."
    )

    if not filtered:

        st.warning(
            "No HFACS categories match the selected filters."
        )

    for level in sorted(level_names, reverse=True):

        level_categories = [
            category
            for category in filtered
            if category["level"] == level
        ]

        if not level_categories:

            continue

        st.markdown(
            f"### Level {ROMAN_LEVELS[level]} "
            f"- {level_names[level]}"
        )

        st.caption(
            f"{len(level_categories)} categories"
        )

        for category in level_categories:

            with st.expander(
                f"{category['id']} - {category['name']}"
            ):

                for label, content in category_sections(
                    category
                ):

                    st.markdown(f"**{label}**")

                    st.write(content)

    st.divider()

    st.subheader("Research references")

    for reference in taxonomy.get("references", []):

        st.markdown(f"- {reference}")

    st.caption(
        "This framework is a provisional adaptation "
        "and is not an independently validated "
        "assessment instrument."
    )