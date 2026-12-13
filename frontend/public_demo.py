"""Credential-free demonstration; all judgments stay in this browser session."""
from io import BytesIO

import streamlit as st
from openpyxl import Workbook
from api_client import api_request, APIError
from demo_image_examples import show_image_examples

CASES = {
    "same": "Road: two reports of the same accident",
    "different": "Road and railway: different accidents",
    "missing": "Level crossing: insufficient information"
}


def make_workbook(data, decision, assessments):
    wb = Workbook()
    readme = wb.active
    readme.title = "README"
    readme.append(["Item", "Value"])
    readme.append(["Data origin", "SYNTHETIC PUBLIC DEMO ONLY"])
    readme.append(["Extraction", "Prepared structured examples, not live Gemini output"])
    readme.append(["Decision", decision])
    readme.append(["Expected comparison", data["expected"]])
    readme.append(["HFACS", "Illustrative judgments; not established causes"])
    ws = wb.create_sheet("Source Mentions")
    fields = list(data["reports"][0]["accident"])
    ws.append(["Report ID", "Event ID", *fields])
    for i, report in enumerate(data["reports"]):
        event_id = "DEMO-E1" if decision == "Same accident" else f"DEMO-E{i + 1}" if decision == "Different accidents" else None
        values = report["accident"]
        ws.append([report["id"], event_id, *["; ".join(values[k]) if isinstance(values[k], list) else values[k] for k in fields]])
    hf = wb.create_sheet("HFACS Assessments")
    hf.append(["Report reference", "Category", "Status", "Confidence", "Evidence"])
    for item in assessments:
        hf.append([item[k] for k in ("report", "factor", "status", "confidence", "evidence")])
    ml = wb.create_sheet("ML Comparison")
    ml.append(["Feature", "Value"])
    for key, value in data["features"].items():
        ml.append([key, value])
    if data["linkage"]:
        for key in ("model_version", "matching_score", "threshold", "prediction", "log_odds", "intercept"):
            ml.append([key, data["linkage"][key]])
        ex = wb.create_sheet("ML Explanation")
        ex.append(["Feature", "Transformed value", "Coefficient", "Contribution"])
        for item in data["linkage"]["contributions"]:
            ex.append([item[k] for k in ("feature", "transformed_value", "coefficient", "contribution")])
    else:
        ml.append(["Rejection", data["comparison_rejected"]])
    for sheet in wb:
        sheet.freeze_panes = "A2"
    output = BytesIO()
    wb.save(output)
    return output.getvalue()


def show_public_demo():
    st.title("AccidentLens BD | Public Demo")
    st.info("No access key required. Explore fictional reports, real trained-model comparison and a session-only research workflow. Prepared extraction examples replace live news search and Gemini in this demo. The full research workspace requires authorized access.")
    if st.sidebar.button("Exit demo / Researcher sign in"):
        st.session_state.clear()
        st.rerun()
    if st.sidebar.button("Reset demo"):
        for key in list(st.session_state):
            if key.startswith("demo_"):
                del st.session_state[key]
        st.rerun()
    st.sidebar.caption("No research database access or external AI/search quota use.")
    section = st.radio("Choose a demonstration", ["Record linkage & HFACS", "Multimodal extraction example"], horizontal=True, key="demo_section")
    if section == "Multimodal extraction example":
        show_image_examples()
        return
    case = st.selectbox("Select a fictional scenario", list(CASES), format_func=CASES.get, key="demo_case")
    if st.button("Load example and run ML comparison", type="primary"):
        st.session_state.pop("demo_data", None)
        st.session_state.pop("demo_assessments", None)
        st.session_state.pop("demo_review", None)
        st.session_state.pop("demo_decision", None)
        try:
            with st.spinner("Running the trained linkage model..."):
                st.session_state["demo_data"] = api_request("GET", "/demo/case", params={"case": case})
        except APIError as error:
            st.error(str(error))
    data = st.session_state.get("demo_data")
    if not data or data["case"] != case:
        st.caption("Load a scenario to begin the demonstration.")
        return
    tabs = st.tabs(["1. Reports & extraction", "2. Record linkage & XAI", "3. HFACS assessment", "4. Analytics & export"])
    with tabs[0]:
        st.subheader("Fictional source reports")
        st.caption("These are prepared structured examples, not live AI extraction outputs or actual news reports.")
        for report in data["reports"]:
            with st.expander(report["id"], expanded=True):
                st.write(report["text"])
                st.json(report["accident"])
        st.checkbox("I reviewed these fictional source reports", key="demo_review")
    with tabs[1]:
        st.subheader("Trained logistic regression comparison")
        result = data["linkage"]
        if result is None:
            st.warning(data["comparison_rejected"] or "Comparison not available.")
        else:
            a, b, c = st.columns(3)
            a.metric("Matching score", f"{result['matching_score']:.6f}")
            b.metric("Threshold", f"{result['threshold']:.2f}")
            c.metric("Model version", result["model_version"])
            st.write(result["recommendation"])
            st.caption("Actual model output computed by the backend for this fixed example (cached for repeat visits). Score is not a calibrated probability.")
            st.bar_chart([{"Feature": x["feature"], "Contribution": x["contribution"]} for x in result["contributions"]], x="Feature", y="Contribution", horizontal=True)
            st.dataframe(result["contributions"], hide_index=True)
            st.write("Intercept:", result["intercept"], "Total log-odds:", result["log_odds"])
        with st.expander("Original comparison features"):
            st.json(data["features"])
        st.caption("Reference: " + data["expected"])
        st.radio("Your reviewed decision (session only)", ["Pending review", "Same accident", "Different accidents", "Insufficient information"], key="demo_decision", disabled=not st.session_state.get("demo_review", False))
    with tabs[2]:
        st.subheader("Illustrative HFACS judgment")
        st.caption("Uses the actual project taxonomy. This limited example is not the full collaborative expert module and does not establish causation.")
        factors = {x["id"]: x for x in data["taxonomy"]}
        factor_id = st.selectbox("HFACS factor", list(factors), format_func=lambda k: k + " | " + factors[k]["name"], key="demo_factor")
        st.write("Evidence required:", factors[factor_id]["evidence_required"])
        with st.form("demo_hfacs"):
            report = st.selectbox("Evidence reference", ["DEMO-A", "DEMO-B"])
            status = st.selectbox("Assessment status", ["insufficient_information", "reported_unverified", "hypothesis", "not_applicable"])
            confidence = st.selectbox("Confidence", ["low", "medium", "high"])
            submitted = st.form_submit_button("Save demonstration judgment", disabled=not st.session_state.get("demo_review", False))
        if submitted:
            rows = st.session_state.setdefault("demo_assessments", [])
            selected = next(x for x in data["reports"] if x["id"] == report)
            row = {"report": report, "factor": factor_id, "status": status, "confidence": confidence, "evidence": selected["text"]}
            rows[:] = [x for x in rows if (x["report"], x["factor"]) != (report, factor_id)]
            rows.append(row)
            st.success("Saved in this demo session only.")
        if st.session_state.get("demo_assessments"):
            st.dataframe(st.session_state["demo_assessments"], hide_index=True)
    with tabs[3]:
        decision = st.session_state.get("demo_decision", "Pending review")
        rows = st.session_state.get("demo_assessments", [])
        st.subheader("Session summary")
        a, b, c = st.columns(3)
        a.metric("Source mentions", 2)
        b.metric("Reviewed events", 1 if decision == "Same accident" else 2 if decision == "Different accidents" else 0)
        c.metric("HFACS judgments", len(rows))
        st.write("Human decision:", decision)
        st.caption("Demo counts only. No shared database writes. No national statistics.")
        st.download_button("Download synthetic demo Excel", data=make_workbook(data, decision, rows), file_name="AccidentLens_BD_SYNTHETIC_DEMO.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
