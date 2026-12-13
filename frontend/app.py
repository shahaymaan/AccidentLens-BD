import streamlit as st

from api_client import api_request, APIError
from public_demo import show_public_demo
from discovery import show_discovery
from extraction import show_extraction
from linkage import show_linkage
from consolidation import show_consolidation
from database import show_database
from hfacs_manual import show_hfacs_manual
from hfacs_assessment import show_hfacs_assessment
from hfacs_workspace import show_collaborative_workspace
from hfacs_network import show_factor_network
from accident_analytics import show_accident_analytics
from research_export import show_research_export



# Application configuration
st.set_page_config(
    page_title="AccidentLens BD",
    page_icon="🚆",
    layout="wide",
    initial_sidebar_state="expanded"
)


# Initialize session state
if "api_key" not in st.session_state:

    st.session_state.api_key = None


# Application branding
def show_header():

    st.title("AccidentLens BD")

    st.caption(
        "Explainable AI-Powered Transportation Accident "
        "Data Generation and Collaborative HFACS Assessment"
    )


# Researcher authentication
def authenticate():

    show_header()

    if st.button("Launch public demo", type="primary"):
        st.session_state["public_demo_active"] = True
        st.rerun()

    st.caption("No access key is needed for the restricted fictional demonstration.")
    st.divider()
    st.subheader("Researcher access")

    st.info(
        "Enter your authorized API access key "
        "to access the research workspace."
    )

    with st.form("login_form", clear_on_submit=True):

        entered_key = st.text_input(
            "Access key",
            type="password"
        )

        submitted = st.form_submit_button(
            "Access workspace"
        )

    if submitted:

        if not entered_key:

            st.warning("Please enter your access key.")

            return

        try:

            api_request(
                "GET",
                "/reports",
                api_key=entered_key,
                params={"limit": 1}
            )

            st.session_state.api_key = entered_key

            st.rerun()

        except APIError as error:

            st.error(str(error))


# Retrieve paginated database records
def retrieve_all(path):

    records = []

    limit = 500

    offset = 0

    while True:

        batch = api_request(
            "GET",
            path,
            api_key=st.session_state.api_key,
            params={
                "limit": limit,
                "offset": offset
            }
        )

        records.extend(batch)

        if len(batch) < limit:

            break

        offset += limit

    return records


# Overview dashboard
def show_overview():

    st.header("Research dashboard")

    try:

        reports = retrieve_all("/reports")

        events = retrieve_all("/events")

    except APIError as error:

        st.error(str(error))

        return

    reviewed_events = [
        event for event in events
        if event["verification_status"] == "reviewed"
    ]

    pending_mentions = [
        report for report in reports
        if report["annotation_status"] == "pending"
    ]

    col1, col2, col3, col4 = st.columns(4)

    col1.metric(
        "Reviewed accident events",
        len(reviewed_events)
    )

    col2.metric(
        "Source reports",
        len({report["report_id"] for report in reports})
    )

    col3.metric(
        "Pending mentions",
        len(pending_mentions)
    )

    col4.metric(
        "Linked mentions",
        sum(
            report["event_id"] is not None
            for report in reports
        )
    )

    st.divider()

    if not reviewed_events:

        st.info(
            "No reviewed accident events are available. "
            "Register and consolidate accident reports "
            "to populate the dashboard."
        )

        return

    # Accident category distribution
    categories = {
        "Road": 0,
        "Railway": 0,
        "Level Crossing": 0
    }

    for event in reviewed_events:

        category = event["accident"]["accident_category"]

        if category in categories:

            categories[category] += 1

    st.subheader("Accident category distribution")

    chart_data = [
        {
            "Category": category,
            "Events": count
        }
        for category, count in categories.items()
    ]

    st.bar_chart(
        chart_data,
        x="Category",
        y="Events"
    )

    st.caption(
        "Counts represent reviewed events in the "
        "application database, not national accident totals."
    )

    st.subheader("Recent consolidated accidents")

    recent_events = [
        {
            "Date": event["accident"]["accident_date"],
            "District": event["accident"]["district"],
            "Location": event["accident"]["location"],
            "Category": event["accident"]["accident_category"],
            "Supporting reports": event["supporting_report_count"]
        }
        for event in reviewed_events[:10]
    ]

    st.dataframe(
        recent_events,
        hide_index=True
    )


# Application navigation
def show_workspace():

    with st.sidebar:

        st.title("AccidentLens BD")

        st.caption("Transportation Safety Research")

        try:

            health = api_request(
                "GET",
                "/health"
            )

            if health["status"] == "healthy":

                st.success("Backend connected")

        except APIError:

            st.error("Backend unavailable")

        st.divider()

        page = st.radio(
            "Research workspace",
            [
                "Overview",
                "News Discovery",
                "AI Extraction",
                "Record Linkage",
                "Accident Database",
                "HFACS Reference Manual",
                "HFACS Assessment",
                "Collaborative Expert Assessment",
                "Factor Network",
                "Analytics",
                "Export Data"
            ],
            key="workspace_page"
        )

        st.caption(
            "Queued articles: "
            + str(len(
                st.session_state.get(
                    "article_analysis_queue", []
                )
            ))
        )

        st.divider()

        if st.button("Sign out"):

            st.session_state.clear()

            st.rerun()

        st.caption("AccidentLens BD | Version 1.0.0")

    show_header()

    if page == "Overview":

        show_overview()

    elif page == "News Discovery":

        show_discovery(st.session_state.api_key)

    elif page == "AI Extraction":

        show_extraction(st.session_state.api_key)
    elif page == "Record Linkage":

        show_linkage(
            st.session_state.api_key,
            retrieve_all
        )
        show_consolidation(
            st.session_state.api_key,
            retrieve_all
        )
    elif page == "Accident Database":

        show_database(
            st.session_state.api_key,
            retrieve_all
        )

    elif page == "HFACS Reference Manual":

        show_hfacs_manual(
            st.session_state.api_key
        )

    elif page == "HFACS Assessment":

        show_hfacs_assessment(
            st.session_state.api_key,
            retrieve_all
        )

    elif page == "Collaborative Expert Assessment":

        show_collaborative_workspace(
            st.session_state.api_key,
            retrieve_all
        )

    elif page == "Factor Network":

        show_factor_network(
            st.session_state.api_key,
            retrieve_all
        )

    elif page == "Analytics":

        show_accident_analytics(
            st.session_state.api_key,
            retrieve_all
        )

    elif page == "Export Data":

        show_research_export(
            st.session_state.api_key,
            retrieve_all
        )

    else:

        st.header(page)

        st.info(
            "This module is currently under development."
        )


# Main application
def main():

    if st.session_state.get("public_demo_active", False):
        show_public_demo()

    elif st.session_state.api_key is None:

        authenticate()

    else:

        show_workspace()


if __name__ == "__main__":

    main()