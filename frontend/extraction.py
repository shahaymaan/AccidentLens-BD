from datetime import date
from urllib.parse import urlsplit

import streamlit as st

from api_client import api_request, APIError
from review import show_review


def validate_report_input(
    source,
    source_url,
    publication_date,
    article_text,
    confirmed
):

    if not source.strip():
        raise ValueError("Enter the news source.")

    try:
        parsed_url = urlsplit(source_url.strip())

        valid_url = (
            parsed_url.scheme in ("http", "https")
            and bool(parsed_url.hostname)
            and parsed_url.username is None
            and parsed_url.password is None
        )

    except ValueError:
        valid_url = False

    if not valid_url:
        raise ValueError("Enter a valid HTTP or HTTPS article URL.")

    parsed_date = None

    if publication_date.strip():

        try:
            parsed_date = date.fromisoformat(
                publication_date.strip()
            ).isoformat()

            if parsed_date != publication_date.strip():
                raise ValueError

        except ValueError:
            raise ValueError(
                "Publication date must use YYYY-MM-DD format."
            ) from None

    if not article_text.strip():
        raise ValueError("Enter the article text.")

    if len(article_text.strip()) > 20000:
        raise ValueError(
            "Article text must not exceed 20,000 characters."
        )

    if not confirmed:
        raise ValueError(
            "Confirm that the report describes an "
            "in-scope transportation accident."
        )

    return parsed_date


def show_extraction(api_key):

    st.header("AI Extraction")

    st.write(
        "Extract structured transportation accident "
        "information from Bengali or English news reports."
    )

    st.info(
        "AI-generated information requires researcher review. "
        "Missing information must remain unknown, and "
        "reported factors do not establish accident causation."
    )

    draft = st.session_state.get(
        "extraction_draft"
    )

    if draft is not None:

        show_extraction_draft(api_key, draft)

        return

    candidate = st.session_state.get(
        "discovery_candidate"
    )

    input_options = ["Manual report"]

    if candidate is not None:
        input_options.insert(0, "Discovered report")

    input_mode = st.radio(
        "Report input method",
        input_options,
        horizontal=True
    )

    selected_report = {}

    if input_mode == "Discovered report":

        selected_report = candidate

        st.subheader("Selected news article")

        st.text(
            selected_report.get("title", "")
        )

        st.text(
            selected_report.get("source_url", "")
        )

        st.caption(
            "Original publication information: "
            + str(
                selected_report.get("published_raw")
                or "Unknown"
            )
        )

    default_source = selected_report.get(
        "source", ""
    )

    default_url = selected_report.get(
        "source_url", ""
    )

    default_language = selected_report.get(
        "language", "bn"
    )

    languages = ["bn", "en"]

    language_index = (
        languages.index(default_language)
        if default_language in languages
        else 0
    )

    form_id = (
        f"extraction_form_{input_mode}_{default_url}"
    )

    with st.form(form_id):

        st.subheader("Source report information")

        col1, col2 = st.columns(2)

        with col1:

            source = st.text_input(
                "News source",
                value=default_source,
                max_chars=200
            )

        with col2:

            language = st.selectbox(
                "Article language",
                languages,
                index=language_index,
                format_func=lambda value: (
                    "Bengali" if value == "bn"
                    else "English"
                )
            )

        source_url = st.text_input(
            "Original article URL",
            value=default_url
        )

        publication_date = st.text_input(
            "Publication date",
            placeholder="YYYY-MM-DD",
            help="Leave blank if the date is unknown."
        )

        article_text = st.text_area(
            "Article text",
            height=300,
            max_chars=20000,
            placeholder=(
                "Paste the relevant Bengali or "
                "English article text here."
            )
        )

        confirmed = st.checkbox(
            "I have reviewed the source and confirm "
            "that it describes a road, railway or "
            "railway level-crossing accident."
        )

        submitted = st.form_submit_button(
            "Extract accident information",
            type="primary"
        )

    if submitted:

        try:

            parsed_date = validate_report_input(
                source,
                source_url,
                publication_date,
                article_text,
                confirmed
            )

            with st.spinner(
                "Extracting accident information using AI..."
            ):

                result = api_request(
                    "POST",
                    "/extraction/extract",
                    api_key=api_key,
                    payload={
                        "article_text": article_text.strip()
                    }
                )

            st.session_state["extraction_draft"] = {
                "source": source.strip(),
                "language": language,
                "source_url": source_url.strip(),
                "publication_date": parsed_date,
                "model_name": result["model_name"],
                "annotation_status": result["annotation_status"],
                "accident": result["accident"]
            }

            st.rerun()

        except ValueError as error:

            st.error(str(error))

        except APIError as error:

            st.error(str(error))



def show_extraction_draft(api_key, draft):

    st.subheader("Extracted accident information")

    st.caption(
        "Review the extracted information before "
        "registering the source report."
    )

    col1, col2 = st.columns(2)

    col1.metric(
        "Extraction model",
        draft["model_name"]
    )

    col2.metric(
        "Review status",
        draft["annotation_status"].capitalize()
    )

    st.write("Source:", draft["source"])

    st.write(
        "Original URL:",
        draft["source_url"]
    )

    with st.expander("Original AI extraction (JSON)"):

        st.json(draft["accident"])

    if draft.get("registration") is None:

        st.warning(
            "This extraction has not been registered "
            "in the accident database."
        )

    show_review(api_key, draft)

    button_label = (
        "Start another report"
        if draft.get("registration") is not None
        else "Discard extraction draft"
    )

    if st.button(
        button_label,
        key="clear_extraction_draft"
    ):

        st.session_state.pop(
            "extraction_draft", None
        )

        st.rerun()