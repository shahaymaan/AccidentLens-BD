import base64
from datetime import date
from urllib.parse import urlsplit

import streamlit as st

from api_client import api_request, APIError
from review import show_review

from discovery import (
    queued_articles,
    render_article_queue,
    load_queued_article,
    complete_queued_article,
    reset_manual_form
)


def validate_report_input(
    source,
    source_url,
    publication_date,
    article_text,
    confirmed,
    image_supplied=False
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

    if not article_text.strip() and not image_supplied:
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

        if draft.get("registration") is not None:

            complete_queued_article(
                draft.get("queue_url")
            )

        show_extraction_draft(api_key, draft)

        return

    render_article_queue(allow_load=True)

    st.divider()

    selected_report = st.session_state.get(
        "active_analysis_article"
    ) or {}

    modes = ["Manual report"] if selected_report else ["Manual report", "Image report"]
    revision = st.session_state.get("extraction_form_revision", 0)
    mode_key = f"report_mode_{revision}_{bool(selected_report)}"
    previous_mode = st.session_state.get("manual_report_input", {}).get("input_mode")

    def remember_mode():
        st.session_state.setdefault("manual_report_input", {})["input_mode"] = st.session_state[mode_key]

    mode = st.radio(
        "Report input method", modes, horizontal=True,
        index=modes.index(previous_mode) if previous_mode in modes else 0,
        key=mode_key, on_change=remember_mode
    )

    if selected_report:

        st.subheader("Selected queued article")

        st.text(
            selected_report.get("title", "")
        )

        st.link_button(
            "Open original article",
            selected_report["source_url"]
        )

        st.warning(
            "Review the original publication and verify "
            "its date. The prefilled search excerpt may "
            "be incomplete. Replace or supplement it with "
            "article text you are authorized to process."
        )

        if st.button("Return article to queue and clear input edits"):

            st.session_state.pop(
                "active_analysis_article", None
            )

            reset_manual_form()

            st.rerun()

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

    form_revision = st.session_state.get(
        "extraction_form_revision", 0
    )

    form_id = (
        f"extraction_form_{form_revision}_{default_url}"
    )


    saved = st.session_state.get(
        "manual_report_input", {}
    )

    def remember_input(field, widget_key):

        st.session_state.setdefault(
            "manual_report_input", {}
        )[field] = st.session_state[widget_key]

    def field_options(field):

        widget_key = f"{form_id}_{field}"

        return {
            "key": widget_key,
            "on_change": remember_input,
            "args": (field, widget_key)
        }

    if saved and not selected_report:

        st.info(
            "Saved manual inputs are protected. "
            "Clear them before loading a queued article."
        )

        if st.button("Clear saved manual inputs"):

            reset_manual_form()

            st.rerun()

    with st.container(border=True):

        st.subheader("Source report information")

        st.caption(
            "Edited inputs are retained in the current "
            "session. Reloading or disconnecting may "
            "still cause information loss."
        )

        col1, col2 = st.columns(2)

        with col1:

            source = st.text_input(
                "News source",
                value=saved.get("source", default_source),
                max_chars=200,
                **field_options("source")
            )

        with col2:

            saved_language = saved.get(
                "language", default_language
            )

            language = st.selectbox(
                "Article language",
                languages,
                index=(
                    languages.index(saved_language)
                    if saved_language in languages
                    else language_index
                ),
                format_func=lambda value: (
                    "Bengali" if value == "bn"
                    else "English"
                ),
                **field_options("language")
            )

        source_url = st.text_input(
            "Original article URL",
            value=saved.get("source_url", default_url),
            **field_options("source_url")
        )

        publication_date = st.text_input(
            "Publication date",
            value=saved.get(
                "publication_date",
                selected_report.get("publication_date") or ""
            ),
            placeholder="YYYY-MM-DD",
            help=(
                "Verify the original publication date. "
                "Leave blank if it remains unknown."
            ),
            **field_options("publication_date")
        )

        article_text = st.text_area(
            "Article text" if mode == "Manual report" else "Optional researcher context (not evidence)",
            value=saved.get(
                "article_text",
                selected_report.get("preview") or ""
            ),
            height=300,
            max_chars=20000,
            placeholder=(
                "Paste the relevant Bengali or "
                "English article text here."
            ),
            **field_options("article_text")
        )

        uploaded = None
        if mode == "Image report":
            st.caption("Upload one readable printed report. Do not upload confidential or unauthorized material. The image is sent to Gemini and is not stored by AccidentLens. Re-upload if you leave this page.")
            upload_key = f"{form_id}_image"
            def remember_upload():
                st.session_state.setdefault("manual_report_input", {})["image_selected"] = bool(st.session_state.get(upload_key))
            uploaded = st.file_uploader(
                "Accident report image (PNG/JPG, maximum 5 MiB)",
                type=["png", "jpg", "jpeg"], key=upload_key,
                on_change=remember_upload
            )
            if uploaded is not None:
                if uploaded.size > 5 * 1024 * 1024:
                    st.error("The image exceeds 5 MiB.")
                else:
                    try:
                        st.image(uploaded.getvalue(), caption="Review the original image before extraction.")
                    except Exception:
                        st.warning("Preview unavailable. Check that the file is a readable PNG or JPEG.")
        confirmed = st.checkbox(
            "I have reviewed the original source, checked "
            "the publication date where available, and "
            "confirmed that the provided report adequately "
            "describes one in-scope transportation accident. "
            "I am authorized to process it with the AI service.",
            value=saved.get("confirmed", False),
            **field_options("confirmed")
        )

        submitted = st.button(
            "Extract accident information",
            type="primary",
            key=f"{form_id}_submit"
        )


    if submitted:

        try:

            image_mode = mode == "Image report"
            if image_mode and uploaded is None:
                raise ValueError("Upload a readable report image first.")
            if image_mode and not 0 < uploaded.size <= 5 * 1024 * 1024:
                raise ValueError("Image must be between 1 byte and 5 MiB.")
            parsed_date = validate_report_input(
                source,
                source_url,
                publication_date,
                article_text,
                confirmed,
                image_supplied=image_mode
            )

            with st.spinner(
                "Extracting accident information using AI..."
            ):

                if image_mode:
                    raw = uploaded.getvalue()
                    mime = "image/png" if uploaded.name.lower().endswith(".png") else "image/jpeg"
                    result = api_request(
                        "POST", "/extraction/image", api_key=api_key,
                        payload={
                            "image_base64": base64.b64encode(raw).decode("ascii"),
                            "mime_type": mime,
                            "article_context": article_text.strip(),
                            "confirmed": True
                        }
                    )
                else:
                    result = api_request(
                        "POST", "/extraction/extract", api_key=api_key,
                        payload={"article_text": article_text.strip()}
                    )

            st.session_state["extraction_draft"] = {
                "queue_url": selected_report.get("source_url"),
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

    registered = draft.get("registration") is not None

    remaining = queued_articles()

    if registered:

        button_label = (
            "Load next queued article"
            if remaining
            else "Start another report"
        )

        st.caption(
            f"Remaining queued articles: {len(remaining)}"
        )

    else:

        button_label = "Discard extraction draft"

        st.caption(
            "Discarding a draft does not remove its article "
            "from the queue, but unsaved edits may be lost."
        )

    if st.button(
        button_label,
        key="clear_extraction_draft"
    ):

        st.session_state.pop(
            "extraction_draft", None
        )

        reset_manual_form()

        if registered and remaining:

            load_queued_article(remaining[0])

        st.rerun()