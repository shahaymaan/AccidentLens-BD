import json

import streamlit as st

from api_client import api_request, APIError

from consolidation import event_label
from hfacs_import import show_expert_import

from hfacs_manual import (
    build_manual_html,
    ROMAN_LEVELS,
    EVIDENCE_GUIDANCE,
    CONFIDENCE_GUIDANCE
)


# Prepare an independent, case-specific assessment package
def build_expert_form_spec(
    event,
    reports,
    taxonomy,
    synthetic=True
):

    event_id = event["event_id"]

    supporting_sources = []

    for report in reports:

        if report.get("event_id") != event_id:

            continue

        supporting_sources.append({
            "mention_id": report["mention_id"],
            "source": report["source"],
            "source_url": report["source_url"],
            "publication_date": report.get(
                "publication_date"
            ),
            "language": report.get("language"),
            "accident": report["accident"]
        })

    return {
        "event_id": event_id,
        "taxonomy_version": taxonomy["version"],
        "synthetic": synthetic,
        "accident": event["accident"],
        "supporting_sources": supporting_sources,
        "categories": taxonomy["categories"],
        "evidence_guidance": EVIDENCE_GUIDANCE,
        "confidence_guidance": CONFIDENCE_GUIDANCE,
        "roman_levels": ROMAN_LEVELS
    }


# Generate Google Apps Script for the questionnaire
def build_google_forms_script(spec):

    data = json.dumps(
        spec,
        indent=2,
        ensure_ascii=True
    )

    script = "const DATA = " + data + ";\n\n"

    script += r'''
// Convert missing values into readable information
function readableValue(value) {

    if (
        value === null
        || value === undefined
        || value === ""
    ) {
        return "Unknown / not reported";
    }

    if (Array.isArray(value)) {
        return value.length
            ? value.join(", ")
            : "None reported";
    }

    return String(value);
}


// Preserve casualty count uncertainty
function formatCasualty(count, qualifier) {

    if (count === null || count === undefined) {
        return "Unknown";
    }

    if (qualifier === "minimum") {
        return "At least " + count;
    }

    if (qualifier === "reported") {
        return count + " (reported)";
    }

    return count + " (qualifier unspecified)";
}


// Generate human-readable accident information
function formatAccident(accident) {

    const fields = [
        ["Accident date", accident.accident_date],
        ["Accident time", accident.accident_time],
        ["Division", accident.division],
        ["District", accident.district],
        ["Upazila", accident.upazila],
        ["Location", accident.location],
        ["Accident category", accident.accident_category],
        ["Accident type", accident.accident_type],
        ["Vehicles involved", accident.vehicle_types]
    ];

    const lines = fields.map(function(field) {
        return field[0] + ": " + readableValue(field[1]);
    });

    lines.push(
        "Fatalities: " + formatCasualty(
            accident.fatalities,
            accident.fatality_qualifier
        )
    );

    lines.push(
        "Injuries: " + formatCasualty(
            accident.injuries,
            accident.injury_qualifier
        )
    );

    if ("reported_factors" in accident) {

        lines.push(
            "Reported contributing factors: "
            + readableValue(accident.reported_factors)
        );

    }

    if ("evidence_notes" in accident) {

        lines.push(
            "\nExtracted evidence notes:\n"
            + readableValue(accident.evidence_notes)
        );

    }

    return lines.join("\n");
}


function createHFACSForm() {

    const prefix = DATA.synthetic
        ? "[SYNTHETIC TEST] "
        : "";

    const title = prefix
        + "AccidentLens BD - HFACS Assessment - "
        + readableValue(DATA.accident.location)
        + " ("
        + readableValue(DATA.accident.accident_date)
        + ")";

    // Create the questionnaire without publishing it
    const form = FormApp.create(title, false);

    form.setDescription(
        "Independent transportation accident assessment.\n\n"
                + "Consult the HFACS Reference Manual supplied "
        + "alongside this questionnaire before responding.\n\n"

        + "You are not required to assess every HFACS category. "
        + "An unassessed category does not indicate that "
        + "the factor was absent.\n\n"

        + "Do not consult AI suggestions or other "
        + "evaluators' judgments.\n\n"
        + "Use only the available evidence and your own professional judgment. "
        + "Hypotheses are not established accident causes.\n\n"
        + "Do not include unnecessary personal identifiers.\n\n"
        + (DATA.synthetic
            ? "This questionnaire contains synthetic test data."
            : "The questionnaire contains reviewed accident information.")
    );

    form.setCollectEmail(false);
    form.setIsQuiz(false);
    form.setPublishingSummary(false);
    form.setAllowResponseEdits(false);
    form.setShowLinkToRespondAgain(false);
    form.setProgressBar(true);
    form.setShuffleQuestions(false);

    // Section 1: Consent
    form.addSectionHeaderItem()
        .setTitle("Participation and consent")
        .setHelpText(
            "Participation is voluntary. Your assessment will be stored "
            + "under a pseudonymous evaluator ID. "
            + "Decline if you do not consent to participation and storage."
        );

    const consent = form.addMultipleChoiceItem()
        .setTitle("Consent")
        .setRequired(true);

    // Section 2: Expert profile and accident information
    const profile = form.addPageBreakItem()
        .setTitle("Expert profile and accident information");

    consent.setChoices([
        consent.createChoice("Yes", profile),
        consent.createChoice(
            "No",
            FormApp.PageNavigationType.SUBMIT
        )
    ]);

    form.addTextItem()
        .setTitle("Evaluator ID")
        .setHelpText("Use your assigned pseudonymous ID.")
        .setRequired(true);

    form.addTextItem()
        .setTitle("Professional role")
        .setRequired(false);

    form.addParagraphTextItem()
        .setTitle("Expertise")
        .setRequired(false);

    form.addTextItem()
        .setTitle("Years of experience")
        .setHelpText("Enter a nonnegative whole number.")
        .setRequired(false);

    form.addCheckboxItem()
        .setTitle("Transport modes")
        .setChoiceValues([
            "Road",
            "Railway",
            "Level Crossing"
        ])
        .setRequired(false);

    form.addListItem()
        .setTitle("HFACS experience")
        .setChoiceValues([
            "No previous experience",
            "Familiar with the framework",
            "Previous research or assessment experience",
            "Extensive professional experience"
        ])
        .setRequired(false);

    form.addListItem()
        .setTitle("Event ID")
        .setChoiceValues([DATA.event_id])
        .setRequired(true);

    form.addListItem()
        .setTitle("Taxonomy version")
        .setChoiceValues([DATA.taxonomy_version])
        .setRequired(true);

    // Display accident information without previous HFACS judgments
    form.addSectionHeaderItem()
        .setTitle("Consolidated accident information")
        .setHelpText(
            formatAccident(DATA.accident)
            + "\n\nSupporting source mentions: "
            + DATA.supporting_sources.length
        );

    form.addSectionHeaderItem()
        .setTitle("Supporting source information")
        .setHelpText(
            "The following are structured source extracts, "
            + "not complete original investigation reports. "
            + "Consult the original sources where available."
        );

    DATA.supporting_sources.forEach(function(source) {

        form.addSectionHeaderItem()
            .setTitle(
                source.source + " | " + source.mention_id
            )
            .setHelpText(
                "Original URL: " + source.source_url
                + "\nPublication date: "
                + (source.publication_date || "Unknown")
                + "\n\n"
                + formatAccident(source.accident)
            );

    });

    // Evidence status and confidence guidance
    const evidenceInstructions = Object.entries(
        DATA.evidence_guidance
    ).map(function(entry) {
        return entry[0] + ": " + entry[1];
    }).join("\n\n");

    const confidenceInstructions = Object.entries(
        DATA.confidence_guidance
    ).map(function(entry) {
        return entry[0] + ": " + entry[1];
    }).join("\n\n");

    form.addSectionHeaderItem()
        .setTitle("Evidence status instructions")
        .setHelpText(evidenceInstructions);

    form.addSectionHeaderItem()
        .setTitle("Evaluator confidence instructions")
        .setHelpText(confidenceInstructions);

    // Sections 3-7: Five HFACS levels
    [5, 4, 3, 2, 1].forEach(function(level) {

        const categories = DATA.categories.filter(
            function(category) {
                return category.level === level;
            }
        );

        form.addPageBreakItem()
            .setTitle(
                "Level " + DATA.roman_levels[level]
                + " - " + categories[0].level_name
            )
            .setHelpText(
                "Consult the reference manual. "
                + "Assess categories where a judgment can be made. "
                + "Use Insufficient information when evidence is inadequate. "
                + "Leave all four fields blank if a category is unassessed. "
                + "Unassessed categories are not considered absent."
            );

        categories.forEach(function(category) {

            const id = category.id;

                        const mode = DATA.accident.accident_category;

            const example = (
                category.examples
                && category.examples[mode]
            ) || "Consult the HFACS Reference Manual.";

            form.addSectionHeaderItem()
                .setTitle(id + " - " + category.name)
                .setHelpText(
                    "Definition:\n"
                    + category.definition

                    + "\n\nIllustrative " + mode + " example:\n"
                    + example

                    + "\nThis example is hypothetical and is not "
                    + "evidence about the selected accident."

                    + "\n\nInclusion criteria:\n"
                    + readableValue(category.inclusion_criteria)

                    + "\n\nExclusion criteria:\n"
                    + readableValue(category.exclusion_criteria)

                    + "\n\nEvidence requirements:\n"
                    + category.evidence_required

                    + "\n\nInvestigative question:\n"
                    + category.question
                );

            form.addListItem()
                .setTitle(id + " - Evidence status")
                .setChoiceValues(
                    Object.keys(DATA.evidence_guidance)
                )
                .setRequired(false);

            form.addListItem()
                .setTitle(id + " - Confidence")
                .setChoiceValues([
                    "Low", "Medium", "High"
                ])
                .setRequired(false);

            form.addParagraphTextItem()
                .setTitle(id + " - Reasoning")
                .setHelpText(
                    "Required whenever this factor is assessed."
                )
                .setRequired(false);

            form.addParagraphTextItem()
                .setTitle(id + " - Evidence reference")
                .setHelpText(
                    "Required for Supported, Reported but unverified, "
                    + "Contradicted and Assessed absent. "
                    + "Provide an identifiable source or document reference."
                )
                .setRequired(false);

        });

    });

    // Final section: Relationships and confirmation
    form.addPageBreakItem()
        .setTitle("Proposed relationships and final confirmation");

        form.addParagraphTextItem()
        .setTitle("Factor relationships")
        .setHelpText(
            "This section is optional.\n\n"

            + "A source factor is a condition that you "
            + "believe may influence another factor.\n"

            + "A target factor is the condition that "
            + "may be influenced.\n\n"

            + "Enter one proposed relationship per line "
            + "using the following format:\n\n"

            + "Source factor ID | Target factor ID | "
            + "Confidence | Reasoning\n\n"

            + "Use the category IDs provided in the "
            + "HFACS framework.\n"

            + "Use Low, Medium or High for confidence.\n\n"

            + "Both factors must have been assessed as "
            + "Supported, Hypothesis or Reported but "
            + "unverified.\n\n"

            + "Leave this field blank if you cannot "
            + "justify a relationship.\n\n"

            + "Proposed relationships represent evaluator "
            + "judgments and do not establish causation."
        )
        .setRequired(false);

    form.addParagraphTextItem()
        .setTitle("Additional observations")
        .setRequired(false);

    form.addMultipleChoiceItem()
        .setTitle("Confirmed")
        .setHelpText(
            "Confirm that this assessment represents "
            + "your own independent, reviewed judgment."
        )
        .setChoiceValues(["Yes", "No"])
        .setRequired(true);

    form.setConfirmationMessage(
        "Thank you. Your response has been submitted."
    );

    Logger.log("Edit URL: " + form.getEditUrl());
    Logger.log("Review the form before publishing it.");

}
'''

    return script


# Display the independent expert assessment package
def show_hfacs_expert(api_key, retrieve_all):

    st.header("Collaborative Expert Assessment")

    st.write(
        "Prepare independent expert assessments "
        "using reviewed accident evidence and the "
        "HFACS reference framework."
    )

    st.info(
        "The independent questionnaire does not include "
        "AI-generated HFACS suggestions or previously "
        "submitted evaluator assessments."
    )

    try:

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
            "No reviewed accident events are available."
        )

        return

    events_by_id = {
        event["event_id"]: event
        for event in reviewed_events
    }

    event_id = st.selectbox(
        "Select accident for independent assessment",
        list(events_by_id),
        index=None,
        format_func=lambda value: event_label(
            events_by_id[value]
        ),
        key="hfacs_expert_event"
    )

    if event_id is None:

        return

    try:

        reports = retrieve_all("/reports")

    except APIError as error:

        st.error(
            f"Unable to retrieve source evidence: {error}"
        )

        return

    event = events_by_id[event_id]

    synthetic = st.checkbox(
        "This is a synthetic test case",
        value=True,
        key=f"hfacs_expert_synthetic_{event_id}"
    )

    spec = build_expert_form_spec(
        event,
        reports,
        taxonomy,
        synthetic=synthetic
    )

    st.subheader("Independent expert assessment package")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "HFACS categories",
        len(spec["categories"])
    )

    col2.metric(
        "Supporting source mentions",
        len(spec["supporting_sources"])
    )

    col3.metric(
        "Taxonomy version",
        spec["taxonomy_version"]
    )

    with st.expander("Accident information"):

        st.json(spec["accident"])

    with st.expander("Supporting source information"):

        st.json(spec["supporting_sources"])

    st.warning(
        "Review the accident information and source extracts "
        "before distributing the questionnaire. "
        "Remove unnecessary personal information and ensure "
        "appropriate research consent and approvals."
    )

    st.download_button(
        "Download HFACS Reference Manual",
        data=build_manual_html(taxonomy),
        file_name=(
            "AccidentLens_BD_HFACS_Manual_"
            f"v{taxonomy['version']}.html"
        ),
        mime="text/html",
        key="hfacs_expert_manual_download"
    )

    st.download_button(
        "Download Google Forms generator",
        data=build_google_forms_script(spec),
        file_name=f"HFACS_Form_{event_id}.gs",
        mime="text/plain",
        key="hfacs_expert_form_download"
    )

    st.caption(
        "Run the generated script in Google Apps Script "
        "to create an unpublished questionnaire. "
        "Review it before publishing or sharing."
    )

    st.divider()

    show_expert_import(
        api_key,
        event_id,
        taxonomy
    )