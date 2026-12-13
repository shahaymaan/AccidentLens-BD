from pathlib import Path

import streamlit as st

ASSETS = Path(__file__).resolve().parent / "demo_assets"


def show_image_examples():
    st.subheader("Multimodal extraction example")
    st.info(
        "Recorded test evidence from December 13, 2026. These are fictional printed report images "
        "and selected observations from earlier Gemini tests, not live extraction or complete raw API responses. "
        "No access key, external AI request or research database access is needed."
    )
    language = st.radio("Example language", ["Bengali", "English"], horizontal=True, key="demo_image_language")
    bn = language == "Bengali"
    path = ASSETS / ("synthetic-image-report-bn.png" if bn else "synthetic-image-report-en.png")
    left, right = st.columns([3, 2])
    with left:
        st.markdown("**Original fictional report image**")
        if not path.is_file():
            st.error("Example image missing from the deployment.")
            return
        st.image(str(path), caption=f"{language} printed report test fixture")
    with right:
        st.markdown("**Expected versus observed extraction**")
        st.caption("Local Bengali JSON and registration" if bn else "English cloud review form")
        values = [
            ("Accident date", "2026-12-01", "2026-12-01"),
            ("Accident time", "09:30", "09:30"),
            ("District", "Cumilla", "Cumilla"),
            ("Category", "Level Crossing", "Level Crossing"),
            ("Vehicles", "Passenger train; car", "Passenger train; car"),
            ("Injuries", "2 reported", "2 reported"),
            ("Fatalities", "Unknown", "Null (unknown)" if bn else "0 (reported)"),
        ]
        st.table([{"Variable": k, "Expected": e, "Observed": o} for k, e, o in values])
    st.caption("The cause is unknown in the source. These two examples do not establish general extraction accuracy.")
    if bn:
        st.success("Recorded outcome: Bengali image extraction and source report registration succeeded locally. Missing fatalities remained unknown in the displayed extraction.")
    else:
        st.warning("Recorded failure: the English cloud review displayed 0 fatalities with a reported qualifier, although the image states that fatalities were not reported. The screenshot alone does not identify whether the model or form handling introduced the error.")
    st.subheader("Human verification exercise")
    st.write("Read the report image. Which fatality count is supported by the source?")
    answer = st.radio("Reviewed fatality value", ["Choose a value", "0 (confirmed zero)", "Unknown (not reported)"], key="demo_image_review_" + ("bn" if bn else "en"))
    if answer == "0 (confirmed zero)":
        st.error("Zero is not supported: an unreported count is not evidence of zero deaths.")
    elif answer == "Unknown (not reported)":
        st.success("Correct. Preserve the missing count and qualifier as null.")
        st.json({"fatalities": None, "fatality_qualifier": None, "injuries": 2, "injury_qualifier": "reported"})
        st.caption("Illustrative reviewed values only. Nothing is registered or written to the research database.")
    st.markdown("**Full workflow:** authorized researcher sign in → AI Extraction → Image report → upload PNG/JPEG → Gemini extraction → human review → optional registration and linkage.")
    st.caption("To run a new image extraction, request the private researcher access key from the developer through Ostad or GitHub.")
