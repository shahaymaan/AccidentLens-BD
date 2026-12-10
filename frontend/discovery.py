from datetime import date, timedelta
from urllib.parse import urlsplit, urlunsplit

import streamlit as st

from api_client import api_request, APIError


# Session-specific article queue
def queued_articles():

    return st.session_state.setdefault(
        "article_analysis_queue", []
    )


def completed_article_urls():

    return st.session_state.setdefault(
        "completed_article_urls", []
    )


def article_is_queued(url):

    return any(
        item["source_url"] == url
        for item in queued_articles()
    )


def reset_manual_form():

    st.session_state.pop("manual_report_input", None)

    st.session_state["extraction_form_revision"] = (
        st.session_state.get("extraction_form_revision", 0) + 1
    )


def add_to_queue(article):

    url = article["source_url"]

    if article_is_queued(url):
        return False

    if url in completed_article_urls():
        return False

    queued_articles().append(dict(article))

    return True


def remove_from_queue(url):

    active = st.session_state.get(
        "active_analysis_article"
    ) or {}

    if active.get("source_url") == url:
        return False

    st.session_state["article_analysis_queue"] = [
        item for item in queued_articles()
        if item["source_url"] != url
    ]

    return True


def load_queued_article(article):

    if st.session_state.get("extraction_draft") is not None:
        return False

    if st.session_state.get("active_analysis_article"):
        return False

    if st.session_state.get("manual_report_input"):
        return False

    st.session_state["active_analysis_article"] = dict(article)

    reset_manual_form()

    return True


def complete_queued_article(url):

    if not url:
        return

    if url not in completed_article_urls():
        completed_article_urls().append(url)

    active = st.session_state.get(
        "active_analysis_article"
    ) or {}

    if active.get("source_url") == url:
        st.session_state.pop("active_analysis_article", None)

    remove_from_queue(url)


def open_extraction():

    if queued_articles():
        load_queued_article(queued_articles()[0])

    st.session_state["workspace_page"] = "AI Extraction"


def render_article_queue(allow_load=False):

    articles = queued_articles()

    active = st.session_state.get(
        "active_analysis_article"
    ) or {}

    st.subheader(
        f"Article Analysis Queue ({len(articles)})"
    )

    st.caption(
        "Queued reports are private to the current browser "
        "session. They are not registered accident records. "
        "The queue may be lost after a reload or disconnection."
    )

    if not articles:

        st.info("The article queue is empty.")

    for index, article in enumerate(articles):

        url = article["source_url"]
        is_active = active.get("source_url") == url

        with st.container(border=True):

            st.text(article.get("title", ""))

            st.caption(
                f"{index + 1}. "
                + (
                    "Currently in extraction"
                    if is_active
                    else "Awaiting extraction"
                )
            )

            col1, col2 = st.columns(2)

            col1.link_button("Original article", url)

            if col2.button(
                "Remove",
                key=f"queue_remove_{index}",
                disabled=is_active
            ):
                remove_from_queue(url)
                st.rerun()

            if allow_load and not active:

                if st.button(
                    "Load into Manual Report",
                    key=f"queue_load_{index}",
                    disabled=bool(
                        st.session_state.get(
                            "manual_report_input"
                        )
                    )
                ):
                    if load_queued_article(article):
                        st.rerun()

    st.caption(
        f"Registered from queue in this session: "
        f"{len(completed_article_urls())}"
    )

    if articles and not allow_load:

        st.button(
            "Open AI Extraction",
            on_click=open_extraction,
            type="primary"
        )


# Normalize fallback feed URLs
def normalize_publisher_url(value):

    try:
        parsed = urlsplit(value or "")
    except ValueError:
        return None

    if (
        parsed.scheme not in ("http", "https")
        or parsed.hostname not in (
            "prothomalo.com",
            "www.prothomalo.com"
        )
        or parsed.username
        or parsed.password
    ):
        return None

    path = parsed.path.rstrip("/")

    if path.startswith("/amp/story/"):
        path = path.replace("/amp/story/", "/", 1)

    if not path:
        return None

    return urlunsplit((
        "https", "www.prothomalo.com", path, "", ""
    ))


def store_search_result(result):

    st.session_state["web_discovery_result"] = result
    st.session_state["rejected_candidate_urls"] = []


# Main discovery interface
def show_discovery(api_key):

    st.header("News Discovery")

    st.write(
        "Search Prothom Alo for potential road, railway "
        "and railway level crossing accident reports."
    )

    st.info(
        "Search results are candidate reports, not verified "
        "accidents. Review the original publication before "
        "extraction. Search coverage is not exhaustive."
    )

    st.caption("News source: Prothom Alo | Bengali")

    today = date.today()

    with st.form("targeted_news_search"):

        category = st.selectbox(
            "Accident category",
            ["Road", "Railway", "Level Crossing", "All categories"]
        )

        col1, col2 = st.columns(2)

        with col1:

            start_date = st.date_input(
                "Publication date from",
                value=today - timedelta(days=365),
                max_value=today
            )

        with col2:

            end_date = st.date_input(
                "Publication date to",
                value=today,
                max_value=today
            )

        keywords = st.text_input(
            "Additional search keywords (optional)",
            max_chars=150,
            placeholder="রেলগেট, train collision, কুমিল্লা",
            help=(
                "Bengali, English and mixed-language keywords "
                "are supported. Separate related keywords "
                "or phrases using commas. All keywords are "
                "submitted as one search query."
            )
        )

        st.caption(
            "Use specific accident-related phrases or "
            "location names to improve search relevance. "
            "Review individual accident reports rather "
            "than aggregate accident statistics."
        )

        max_results = st.selectbox(
            "Maximum search results",
            [5, 10, 20],
            index=1
        )

        search_clicked = st.form_submit_button(
            "Search accident news",
            type="primary"
        )

    if search_clicked:

        if start_date > end_date:

            st.error(
                "Start date must not be later than end date."
            )

        else:

            st.session_state.pop("web_discovery_result", None)

            try:

                with st.spinner("Searching Prothom Alo..."):

                    result = api_request(
                        "POST",
                        "/discovery/web-search",
                        api_key=api_key,
                        payload={
                            "category": category,
                            "start_date": start_date.isoformat(),
                            "end_date": end_date.isoformat(),
                            "keywords": keywords,
                            "max_results": max_results
                        }
                    )

                store_search_result(result)

            except APIError as error:

                st.error(str(error))


    # Keep the existing feed discovery as an optional fallback
    with st.expander("Alternative: recent news feed"):

        st.caption(
            "Recent feed discovery is not a historical search. "
            "The date range and category filters above do not "
            "apply to this fallback."
        )

        if st.button("Search recent Prothom Alo feed"):

            st.session_state.pop("web_discovery_result", None)

            try:

                with st.spinner("Checking recent news feed..."):

                    feed_result = api_request(
                        "GET",
                        "/discovery/search",
                        api_key=api_key
                    )

                candidates = []
                seen = set()

                for item in feed_result.get("candidates", []):

                    if item.get("source") != "Prothom Alo":
                        continue

                    url = normalize_publisher_url(
                        item.get("source_url")
                    )

                    if not url or url in seen:
                        continue

                    seen.add(url)

                    candidates.append({
                        **item,
                        "source_url": url,
                        "publication_date": None,
                        "date_status": "requires_verification",
                        "preview": "",
                        "keyword_match": True
                    })

                store_search_result({
                    "provider": "RSS",
                    "total_candidates": len(candidates),
                    "candidates": candidates
                })

            except APIError as error:

                st.error(str(error))

    result = st.session_state.get("web_discovery_result")

    if result is not None:

        show_search_results(result)

    st.divider()

    render_article_queue()


def show_search_results(result):

    st.subheader("Candidate accident reports")

    candidates = result.get("candidates", [])

    rejected = st.session_state.get(
        "rejected_candidate_urls", []
    )

    visible = [
        item for item in candidates
        if item["source_url"] not in rejected
    ]

    col1, col2, col3 = st.columns(3)

    col1.metric("Candidates", len(candidates))

    col2.metric(
        "Keyword matches",
        sum(bool(item.get("keyword_match")) for item in candidates)
    )

    col3.metric(
        "Dates to verify",
        sum(
            item.get("date_status") == "requires_verification"
            for item in candidates
        )
    )

    if result.get("credits_used") is not None:

        st.caption(
            f"Search API credits used: {result['credits_used']}"
        )

    if result.get("query"):

        st.caption("Search query: " + result["query"])

    if candidates and not any(
        item.get("keyword_match") for item in candidates
    ):

        st.warning(
            "No headlines matched the selected category keywords. "
            "Review the candidates carefully or refine the search."
        )

    if not visible:

        st.info(
            "No remaining candidates. Try different keywords "
            "or use the recent news feed."
        )

    for index, article in enumerate(visible):

        url = article["source_url"]
        already_queued = article_is_queued(url)
        completed = url in completed_article_urls()

        with st.container(border=True):

            st.text(article.get("title", ""))

            st.caption(
                f"{article['source']} | "
                f"{article.get('publication_date') or 'Date unknown'}"
            )

            if article.get("date_status") == "requires_verification":

                st.warning(
                    "Publication date requires verification. "
                    "This article is not confirmed to be within "
                    "the selected date range."
                )

                if article.get("published_raw"):
                    st.caption(str(article["published_raw"]))

            if not article.get("keyword_match"):

                st.caption(
                    "Headline relevance requires manual screening."
                )

            with st.expander("Review available article text"):

                preview = article.get("preview", "")

                if preview:

                    st.code(
                        preview,
                        language=None,
                        wrap_lines=True
                    )

                    st.caption(
                        "Use the copy icon to copy this preview. "
                        "This is a search excerpt, not a complete article."
                    )

                else:

                    st.info(
                        "No article preview is available. "
                        "Open the original article to review it."
                    )

            st.link_button("Open original article", url)

            col1, col2 = st.columns(2)

            if col1.button(
                "Registered"
                if completed
                else "Already queued"
                if already_queued
                else "Add for analysis",
                key=f"discovery_add_{index}_{url}",
                disabled=already_queued or completed
            ):

                add_to_queue(article)
                st.rerun()

            if col2.button(
                "Reject candidate",
                key=f"discovery_reject_{index}_{url}",
                disabled=already_queued or completed
            ):

                st.session_state.setdefault(
                    "rejected_candidate_urls", []
                ).append(url)

                st.rerun()