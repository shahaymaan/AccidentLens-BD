import io
import json

from datetime import datetime, timezone

import streamlit as st

from api_client import api_request, APIError


ACCIDENT_FIELDS = [
    "accident_date",
    "accident_time",
    "division",
    "district",
    "upazila",
    "location",
    "accident_category",
    "accident_type",
    "vehicle_types",
    "fatalities",
    "fatality_qualifier",
    "injuries",
    "injury_qualifier"
]


REVIEW_FIELDS = [
    "review_id",
    "event_id",
    "evaluator_id",
    "assessment_mode",
    "collection_method",
    "taxonomy_version",
    "professional_role",
    "expertise",
    "years_experience",
    "transport_modes",
    "hfacs_experience",
    "consent",
    "additional_observations",
    "created_at"
]


def select_fields(record, fields):

    return {
        field: record.get(field)
        for field in fields
    }


def build_export_tables(
    events,
    reports,
    reviews,
    taxonomy
):

    reviewed = [
        event for event in events
        if event["verification_status"] == "reviewed"
    ]

    event_ids = {
        event["event_id"] for event in reviewed
    }

    selected_reviews = [
        review for review in reviews
        if review["event_id"] in event_ids
    ]

    categories = sorted(
        taxonomy["categories"],
        key=lambda category: (
            category["level"],
            category["id"]
        )
    )

    factor_ids = [
        category["id"] for category in categories
    ]

    event_columns = [
        "event_id",
        *ACCIDENT_FIELDS,
        "verification_status",
        "supporting_report_count",
        "linked_mention_count",
        "conflict_notes"
    ]

    event_rows = [
        {
            **select_fields(event, event_columns),
            **select_fields(
                event["accident"],
                ACCIDENT_FIELDS
            )
        }
        for event in reviewed
    ]

    source_columns = [
        "report_id",
        "mention_id",
        "event_id",
        "source",
        "source_url",
        "language",
        "publication_date",
        "retrieved_at",
        "annotation_status",
        *ACCIDENT_FIELDS,
        "reported_factors",
        "evidence_notes"
    ]

    source_rows = [
        {
            **select_fields(report, source_columns),
            **select_fields(
                report["accident"],
                ACCIDENT_FIELDS + [
                    "reported_factors",
                    "evidence_notes"
                ]
            )
        }
        for report in reports
    ]

    review_rows = [
        select_fields(review, REVIEW_FIELDS)
        for review in selected_reviews
    ]

    metadata_fields = [
        "review_id",
        "event_id",
        "evaluator_id",
        "assessment_mode",
        "taxonomy_version"
    ]

    assessment_columns = [
        *metadata_fields,
        "factor_id",
        "evidence_status",
        "confidence",
        "reasoning",
        "evidence_reference"
    ]

    relationship_columns = [
        *metadata_fields,
        "source_factor_id",
        "target_factor_id",
        "confidence",
        "reasoning"
    ]

    matrix_columns = [
        *metadata_fields,
        *factor_ids
    ]

    assessment_rows = []
    relationship_rows = []
    matrix_rows = []

    for review in selected_reviews:

        metadata = select_fields(
            review, metadata_fields
        )

        for assessment in review["assessments"]:

            assessment_rows.append({
                **metadata,
                **assessment
            })

        for relationship in review["relationships"]:

            relationship_rows.append({
                **metadata,
                **relationship
            })

        if review["taxonomy_version"] == taxonomy["version"]:

            matrix = {
                **metadata,
                **{
                    factor_id: None
                    for factor_id in factor_ids
                }
            }

            for assessment in review["assessments"]:

                factor_id = assessment["factor_id"]

                if factor_id in factor_ids:

                    matrix[factor_id] = (
                        assessment["evidence_status"]
                    )

            matrix_rows.append(matrix)

    taxonomy_columns = [
        "taxonomy_version",
        "id",
        "level",
        "level_name",
        "name",
        "definition",
        "keywords",
        "evidence_required",
        "question",
        "examples",
        "inclusion_criteria",
        "exclusion_criteria"
    ]

    taxonomy_rows = [
        {
            "taxonomy_version": taxonomy["version"],
            **category
        }
        for category in categories
    ]

    notes = {
        "Dataset": "AccidentLens BD Research Dataset",

        "Exported at UTC": datetime.now(
            timezone.utc
        ).isoformat(),

        "Taxonomy version": taxonomy["version"],

        "Accident Events":
            "One row per reviewed consolidated accident.",

        "Source Mentions":
            "All registered mentions, including unlinked "
            "mentions and mentions not belonging to reviewed events.",

        "HFACS Reviews":
            "Independent and individual reviews retained separately.",

        "HFACS Assessments":
            "One row per explicitly assessed factor.",

        "HFACS Relationships":
            "Evaluator-proposed influences, not proven causation.",

        "HFACS Matrix":
            "One row per review of the current taxonomy version.",

        "HFACS Taxonomy":
            "Current framework definitions and coding guidance.",

        "Join event tables":
            "Use event_id.",

        "Join HFACS tables":
            "Use review_id.",

        "Join taxonomy":
            "Use taxonomy_version and factor_id (taxonomy id).",

        "Missing counts":
            "Blank casualty cells are unknown, not zero.",

        "Minimum counts":
            "A minimum qualifier denotes an at-least count.",

        "Unassessed factors":
            "Blank matrix cells do not indicate factor absence.",

        "Evidence statuses":
            "Preserve all seven nominal evidence statuses.",

        "Array fields":
            "Lists and dictionaries are exported as JSON text.",

        "Statistical limitation":
            "News-derived records may not represent all accidents.",

        "Data governance":
            "Verify consent and remove unnecessary identifiers "
            "before sharing. Development records may be synthetic."
    }

    return {
        "README": (
            ["Item", "Description"],
            [
                {
                    "Item": key,
                    "Description": value
                }
                for key, value in notes.items()
            ]
        ),
        "Accident Events": (
            event_columns,
            event_rows
        ),
        "Source Mentions": (
            source_columns,
            source_rows
        ),
        "HFACS Reviews": (
            REVIEW_FIELDS,
            review_rows
        ),
        "HFACS Assessments": (
            assessment_columns,
            assessment_rows
        ),
        "HFACS Relationships": (
            relationship_columns,
            relationship_rows
        ),
        "HFACS Matrix": (
            matrix_columns,
            matrix_rows
        ),
        "HFACS Taxonomy": (
            taxonomy_columns,
            taxonomy_rows
        )
    }


def excel_value(value):

    if isinstance(value, (list, dict)):

        return json.dumps(
            value,
            ensure_ascii=False
        )

    return value


def build_excel_workbook(tables):

    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment
    from openpyxl.utils import get_column_letter

    workbook = Workbook()

    workbook.remove(workbook.active)

    for name, (columns, rows) in tables.items():

        sheet = workbook.create_sheet(name)

        sheet.append(columns)

        for row_number, row in enumerate(rows, start=2):

            for column_number, column in enumerate(
                columns, start=1
            ):

                value = excel_value(row.get(column))

                if isinstance(value, str) and len(value) > 32767:

                    raise ValueError(
                        f"Excel text limit exceeded in "
                        f"{name}, row {row_number}, "
                        f"column {column}."
                    )

                cell = sheet.cell(
                    row=row_number,
                    column=column_number,
                    value=value
                )

                # Preserve source-derived text as literal text
                # rather than executable Excel formulas.
                if isinstance(value, str):

                    cell.data_type = "s"

        for cell in sheet[1]:

            cell.font = Font(
                bold=True,
                color="FFFFFF"
            )

            cell.fill = PatternFill(
                "solid",
                fgColor="244762"
            )

            cell.alignment = Alignment(
                vertical="center",
                wrap_text=True
            )

        sheet.row_dimensions[1].height = 30

        sheet.freeze_panes = "A2"

        sheet.auto_filter.ref = sheet.dimensions

        for index, column in enumerate(columns, start=1):

            values = [
                len(str(excel_value(row.get(column))))
                for row in rows[:200]
                if row.get(column) is not None
            ]

            width = min(
                65,
                max([14, len(column) + 3] + values)
            )

            sheet.column_dimensions[
                get_column_letter(index)
            ].width = width

    output = io.BytesIO()

    workbook.save(output)

    workbook.close()

    return output.getvalue()


def show_research_export(api_key, retrieve_all):

    st.header("Research Data Export")

    st.write(
        "Download structured accident records, source "
        "mentions and HFACS judgments for statistical analysis."
    )

    st.warning(
        "The workbook includes evaluator identifiers, "
        "researcher notes and source-derived information. "
        "Only export data you are authorized to access and use."
    )

    try:

        events = retrieve_all("/events")

        reports = retrieve_all("/reports")

        reviews = retrieve_all("/hfacs/reviews")

        taxonomy = api_request(
            "GET",
            "/hfacs/taxonomy",
            api_key=api_key
        )

    except APIError as error:

        st.error(f"Unable to retrieve export data: {error}")

        return

    tables = build_export_tables(
        events,
        reports,
        reviews,
        taxonomy
    )

    st.subheader("Workbook contents")

    st.dataframe([
        {
            "Worksheet": name,
            "Records": len(rows),
            "Columns": len(columns)
        }
        for name, (columns, rows) in tables.items()
    ], hide_index=True)

    st.caption(
        "The workbook preserves numeric casualty counts, "
        "missing values, casualty qualifiers, source "
        "traceability and original evaluator judgments."
    )

    confirmed = st.checkbox(
        "I confirm that I am authorized to export these records.",
        key="research_export_confirmed"
    )

    if confirmed:

        try:

            workbook = build_excel_workbook(tables)

        except Exception as error:

            st.error(f"Unable to generate Excel workbook: {error}")

            return

        st.download_button(
            "Download research dataset (.xlsx)",
            data=workbook,
            file_name="AccidentLens_BD_Research_Dataset.xlsx",
            mime=(
                "application/vnd.openxmlformats-"
                "officedocument.spreadsheetml.sheet"
            ),
            type="primary"
        )