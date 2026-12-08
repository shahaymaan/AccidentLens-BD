import streamlit as st

from api_client import api_request, APIError


def show_discovery(api_key):
    st.header("News Discovery")

    st.write(
        "Discover potential transportation accident reports "
        "from supported Bengali and English news sources."
    )

    st.info(
        "Discovered articles are candidate reports, not verified "
        "accident records. Review the original source before "
        "extracting or registering accident information."
    )

    if st.button(
        "Search news sources",
        type="primary"
    ):
        st.session_state.pop("discovery_result", None)
        st.session_state.pop("discovery_candidate", None)
        st.session_state.pop("discovery_selection", None)

        try:
            with st.spinner("Searching supported news sources..."):
                result = api_request(
                    "GET",
                    "/discovery/search",
                    api_key=api_key
                )

            st.session_state["discovery_result"] = result

        except APIError as error:
            st.error(str(error))

    result = st.session_state.get("discovery_result")

    if result is None:
        st.caption(
            "Click Search news sources to begin discovery."
        )
        return

    sources = result.get("sources", [])
    candidates = result.get("candidates", [])

    successful_sources = sum(
        source.get("status") == "success"
        for source in sources
    )

    col1, col2, col3 = st.columns(3)

    col1.metric("Supported sources", len(sources))
    col2.metric("Successful sources", successful_sources)
    col3.metric("Candidate reports", len(candidates))

    st.subheader("Source availability")

    source_rows = [
        {
            "Source": source.get("source"),
            "Status": source.get("status"),
            "Feed format": source.get("feed_format"),
            "Available articles": source.get("available_articles"),
            "Candidates": source.get("candidate_articles"),
            "Error": source.get("error_type")
        }
        for source in sources
    ]

    if source_rows:
        st.dataframe(source_rows, hide_index=True)

    if successful_sources < len(sources):
        st.warning(
            "One or more news sources could not be accessed. "
            "Discovery results may be incomplete."
        )

    st.divider()
    st.subheader("Candidate accident reports")

    if not candidates:
        st.info(
            "No candidate reports were returned by the "
            "current search. You can still use manually "
            "provided article text for AI extraction "
            "once the extraction interface is available."
        )
        return

    candidate_rows = [
        {
            "Source": candidate.get("source"),
            "Language": candidate.get("language"),
            "Headline": candidate.get("title"),
            "Published": candidate.get("published_raw"),
            "URL": candidate.get("source_url")
        }
        for candidate in candidates
    ]

    st.dataframe(
        candidate_rows,
        hide_index=True,
        column_config={
            "URL": st.column_config.LinkColumn("Original article")
        }
    )

    st.caption(
        "Results depend on current feed availability and "
        "keyword filtering. They are not an exhaustive "
        "inventory of transportation accidents."
    )

    selected_index = st.selectbox(
        "Select a candidate report",
        options=list(range(len(candidates))),
        format_func=lambda index: (
            f"{candidates[index]['source']} | "
            f"{candidates[index]['title']}"
        ),
        index=None,
        placeholder="Choose an article",
        key="discovery_selection"
    )

    if selected_index is not None:
        candidate = candidates[selected_index]

        if st.button("Select for AI Extraction"):
            st.session_state["discovery_candidate"] = candidate
            st.success(
                "Candidate report selected for extraction."
            )

            st.caption(
                "The extraction form will be connected "
                "in the next development step."
            )

    saved_candidate = st.session_state.get(
        "discovery_candidate"
    )

    if saved_candidate is not None:
        st.subheader("Selected report")
        st.text(saved_candidate.get("title", ""))
        st.text(saved_candidate.get("source_url", ""))