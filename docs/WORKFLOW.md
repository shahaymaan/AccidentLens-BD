# AccidentLens BD — Complete user and evaluator workflow

Ostad AI & ML Engineering Bootcamp | Module 28 | Version 1.0.0 | Shah Aymaan Ibtihal

**Live app:** https://accidentlens-bd-frontend.onrender.com
**Source:** https://github.com/shahaymaan/AccidentLens-BD
**API:** https://accidentlens-bd-backend-eu.onrender.com/docs

Authorized evaluators may contact me through Ostad or [GitHub](https://github.com/shahaymaan). I will provide the full research-workspace access key privately upon request. The public demo needs no key. Gemini and Tavily credentials remain on the backend and are not provided to visitors. Free Render services may take time to wake; refresh or retry a failed read once the backend is healthy. Do not blindly retry a write after a timeout.

## Start here: a practical evaluator walkthrough

**Choose your route:**

| Route | Access | What you can verify |
|---|---|---|
| A — Public demo (recommended first) | No key | Prepared reports, actual model comparison, explanation, human decision, HFACS, demo export and recorded image-extraction examples |
| B — Full research workflow | Key supplied privately upon contact | Live discovery, Gemini text/image extraction, review, persistence, expert assessment and full export |
| C — Troubleshooting | No key for public health check | Recovery from cold starts, missing dates, incomplete evidence and uncertain linkage |

The video is not included in this submission. This written walkthrough and the live application are provided to enable hands-on evaluation; they do not constitute a recorded video. All screenshots below are actual development/deployment screens, some from earlier synthetic test sessions. They illustrate the interface, not a guarantee that earlier records still exist on the free cloud service.

![Landing page with public demo and researcher access](screenshots/public-entry.webp)

### Public demo quick exercise — about five minutes

![Public demonstration scenario selector](screenshots/public-demo.webp)

Select **Record linkage & HFACS** under Choose a demonstration. Use the first scenario, **Road: two reports of the same accident**. The two fictional reports describe a bus/truck collision at the same Bogura junction, five minutes apart. A reports two injuries, while B does not report a count. Unknown counts are not zero.

| Tab | Action | Expected result |
|---|---|---|
| 1. Reports & extraction | Read DEMO-A and DEMO-B; tick **I reviewed these fictional source reports** | Two reviewed source examples |
| 2. Record linkage & XAI | Inspect score and feature contributions; choose **Same accident** under Your reviewed decision (session only) | Score 0.999922 (displayed rounded), threshold 0.93; one human-reviewed event |
| 3. HFACS assessment | Select **II07 — Physical environment**; Evidence reference DEMO-A; status `reported_unverified`; confidence `low` (illustrative choice); **Save demonstration judgment** | One session-only judgment; wet surface reported, causation unknown |
| 4. Analytics & export | Inspect counts and select **Download synthetic demo Excel** | 2 source mentions, 1 reviewed event, 1 HFACS judgment; five worksheets |

Open the downloaded Excel file and check that both source mentions share `DEMO-E1`, injury counts are not summed, and the README labels the data as synthetic. These are expected UI results from the implementation, not a claim that the browser export check has been independently performed. The backend comparison score was measured locally and on Render.

For a contrasting result, select the **different-accident** option, reload it and compare the lower score with 0.93; choose Different accidents only after source review. For the level-crossing missing-information example, inspect the explicit comparison rejection. Download before changing scenarios because loading a new scenario resets demo judgments.

### Genuine model failure — separate from missing-input rejection

In the held-out evaluation, two known matching pairs scored about 0.8417 and 0.5844, below the chosen 0.93 threshold. Both were false negatives; 8 of 10 true matches were identified. These are recorded evaluation results, not additional selectable demo scenarios. The insufficient-information scenario instead exercises a deliberate pre-inference guard. See [README model evaluation](../README.md#6-machine-learning-methodology-and-evaluation) for the baseline and confusion matrix. The distinction matters: a rejected comparison is not necessarily an incorrect classification.

## A. Public demonstration (no access key)

1. Open the live application in a browser. Click **Launch public demo**. The demo is deliberately separated from the full research workspace.
2. Choose **Record linkage & HFACS**. Under **Select a fictional scenario**, choose Road: two reports of the same accident. Click **Load example and run ML comparison**.
3. In **1. Reports & extraction**, expand DEMO-A and DEMO-B and compare the fictional texts with the prepared structured variables. Confirm **I reviewed these fictional source reports**. These are prepared examples, not fresh Gemini output or actual news.
4. In **2. Record linkage & XAI**, examine the matching score, threshold (0.93), recommendation, raw comparison features and signed feature contributions. Review the intercept and total log-odds. Select a human decision; the ML recommendation does not make that decision for you.
5. In **3. HFACS assessment**, choose a taxonomy factor, inspect its evidence requirement, select a report reference, evidence status and confidence, and save an illustrative judgment. For example, the fictional wet-road statement could justify examining II07 (Physical environment) as reported but unverified; it does not establish a cause. The demo supports a subset of research assessment statuses.
6. In **4. Analytics & export**, inspect the session counts, decision and assessments. Click **Download synthetic demo Excel**. The workbook contains README, Source Mentions, HFACS Assessments, ML Comparison and, where a prediction exists, ML Explanation. It is not the eight-sheet research export.
7. Select the different-accident scenario and load it; the expected result is match not established. Then load the insufficient-information level crossing scenario: missing date and location trigger comparison rejection rather than an unsupported score. Loading another case clears the previous demo review, decision and judgments; download each output before changing cases.
8. Use **Reset demo** to clear example state or **Exit demo / Researcher sign in** to return to the entry page.

| Scenario | Observed matching score | Expected interpretation |
|---|---:|---|
| Same fictional accident | 0.9999217 | Suggested match |
| Different fictional accidents | 0.1983174 | Match not established |
| Insufficient information | Not computed | Comparison rejected |

These fixed examples demonstrate backend inference, not independent model validation. The demo does not execute live news discovery or Gemini, access the shared SQLite database, or run the full collaborative expert workflow. All demonstration judgments stay in the current session.

### A2. Public multimodal image example — no access key

1. From the public demo, choose **Multimodal extraction example** under Choose a demonstration.
2. Select **Bengali**. Read the original fictional report image and compare the Expected and Observed columns. The earlier local Gemini test preserved missing fatalities as null and registered the report successfully.
3. Select **English**. The recorded cloud review showed `0 (reported)` fatalities even though the image does not report a fatality count. This is an observed discrepancy, not a verified diagnosis of the model or form handling.
4. Under **Human verification exercise**, select **Unknown (not reported)**. The demonstration should confirm the correction and display null fatalities and qualifier, two reported injuries. Selecting zero should show an error.
5. Switch back to **Record linkage & HFACS** to continue the original demo. No new Gemini call or database write occurs in this image exercise. To extract a new image, use the protected workflow below.

![Local public Bengali image example with recorded extraction comparison](screenshots/public-image-demo.webp)

This screenshot verifies local rendering. The English interaction and cloud frontend are separate release checks. The two recorded examples are not complete raw API responses or a general accuracy study.

## B. Full research workspace (authorized access)

### 1. Sign in and discover reports

- Return to the landing page, enter the privately provided application access key, and select **Access workspace**. Check for backend connectivity. Never enter the Gemini or Tavily key here.
- Open **News Discovery**. Select Road, Railway, Level Crossing or All categories. Choose a publication date range and maximum results (5, 10 or 20). For an example historical search, use 2024-01-01 to 2026-12-10 with Road and `বাসের ধাক্কা`. For railway try `ট্রেন লাইনচ্যুত`; for level crossing try `রেলগেটে ট্রেনের ধাক্কা`. Bengali, English and mixed input is supported; commas are included in one query, not separate Boolean searches.
- Click **Search accident news**. Screen candidates using the headline, available excerpt and original article. Reject aggregate statistics, multi-accident reports, unrelated stories and out-of-range publications. Dates marked unknown require manual verification; keyword matches are not verified relevance. Refine keywords or use the recent-feed fallback (not a historical search) if needed.
- Click **Add for analysis** for suitable individual-accident reports. Check the Article Analysis Queue; duplicates within the queue are blocked. Remove unwanted waiting candidates. Click **Open AI Extraction** to load the first queued article; additional reports remain queued.

![Earlier live news discovery interface](screenshots/news-discovery.webp)

![Earlier queue with one active and one waiting candidate](screenshots/article-queue.webp)

### 2. Extract and review

- In **AI Extraction → Manual report**, inspect the source, language, URL, available publication date and search excerpt. Verify metadata and supplement the excerpt with sufficient text you are authorized to process (or a clearly identified factual summary). Do not submit confidential records or personal identifiers.
- Confirm that you reviewed the source and the text describes one in-scope event. Click **Extract accident information**. Gemini generates structured English research variables from Bengali or English input.
- In **Review and register accident information**, compare every field with the source. Correct errors and mistranslations, keep unknown dates/times and counts blank, enter zero only when explicitly reported, use the appropriate reported/minimum casualty qualifier, and distinguish allegations from established evidence. Do not infer accident causation. Save review edits if needed.
- Confirm review and click **Register reviewed report**. Record the Report ID and Mention ID. A newly registered mention is pending linkage, not an independently verified event. Select **Load next queued article** or **Start another report**. The completed queue item is removed after successful registration.

![Manual report with prefilled source fields](screenshots/manual-report.webp)

![Successful registration during cloud smoke testing](screenshots/cloud-registration.webp)

### 3. Independently enter a manual report

If no suitable search result is found, or to test direct entry, use **AI Extraction → Manual report** without selecting a discovery candidate. Return an active article to the queue only if you intend to clear its edits; clear saved independent inputs explicitly before loading another queued article. Committed widget edits survive normal navigation in the same session, but reload/disconnection can lose them.

For an optional controlled exercise, use the following fictional example only. Do not mix it with actual research statistics.

| Field | Value |
|---|---|
| News source | SYNTHETIC Evaluator Example |
| Language | English |
| Original article URL | https://example.com/accidentlens-evaluator-railway-001 |
| Publication date | 2026-12-02 |

> On 2 December 2026 at 06:40, two passenger train coaches derailed near a station in Sylhet district. The report explicitly stated zero fatalities and injuries. Preliminary observations reportedly identified damage to a section of rail; its role in the derailment had not been established. Maintenance history, supervision and driver actions were not disclosed. This is a fictional example, not an actual accident report.

Follow the extraction and review steps above. The URL is a fictional identifier, not a news page. If already registered, use the existing mention or a unique clearly fictional test identifier. Retain the synthetic source label and evidence note. Do not register synthetic examples in a dataset intended to represent real accidents.

### 3a. Worked example: two independent source mentions of one event

For a controlled end-to-end check, use the fictional Sylhet report above as Report A, then enter the following second report using Manual report. This pair is separate from the fixed public-demo scenarios. Only use this exercise in a permitted test dataset; the shared cloud database is not isolated per user. Use unique synthetic URLs if needed and do not create a second event for a known duplicate.

| Field | Report B |
|---|---|
| News source | SYNTHETIC Evaluator Example B |
| Language | English |
| Original article URL | https://example.com/accidentlens-evaluator-railway-002 |
| Publication date | 2026-12-02 |

> On 2 December 2026 at approximately 06:45, two passenger train coaches derailed near a station in Sylhet district. This account did not provide a fatality or injury count. The precise cause was not established. This is a fictional second account of the same demonstration event as Report A.

Review each extraction independently; confirm Report A explicitly states zero fatalities and injuries and Report B leaves the counts unknown (absence of a reported casualty count is not proof of zero). The two times differ by five minutes. Ensure category Railway, district Sylhet and vehicle information agree with the text. Register both, compare their mention IDs, and consolidate into **one** event only after human review. Retain the explicit zero counts from A with source provenance and explain B's missing values and the approximate-time difference. The actual model score for this newly supplied pair is not precomputed or guaranteed. If comparison is rejected because the station is not specific enough, preserve the uncertainty rather than inventing a place; human consolidation still requires sufficient evidence of identity.

For a simpler exact fixed example, use the credential-free public demo. This authorized manual exercise calls Gemini and creates records, so do not repeat unnecessarily.

### 3b. Multimodal worked example — upload a printed report

1. In the authorized workspace, open **AI Extraction**. If another report is active, return it to the queue or finish/discard its draft explicitly. Select **Image report**.
2. Enter source `Synthetic multimodal test`, language Bengali or English, original URL `https://example.com/accidentlens-image-bn` or `https://example.com/accidentlens-image-en`, and leave publication date and researcher context blank. Use the appropriate [Bengali fixture](examples/synthetic-image-report-bn.png) or [English fixture](examples/synthetic-image-report-en.png). These are fictional reports, not real news.
3. Upload the PNG, inspect the preview, confirm authorization and source review, then click **Extract accident information**. The backend sends the image to Gemini; do not upload confidential reports. The image is not stored by AccidentLens BD.
4. Compare against the source: accident date 2026-12-01, time 09:30, district Cumilla, Level Crossing, passenger train and car collision, two reported injuries, fatalities unknown and cause unknown. The publication date is not stated separately. **In the actual English cloud test, the review form displayed zero reported fatalities. Clear the count and choose Unknown for its qualifier.** Missing casualty information is not evidence of zero. Do not register until verified.
5. Optionally register the corrected fictional mention in an authorized test dataset, then proceed to Record Linkage. If both language fixtures are used, they describe the same fictional event; verify before consolidation. Do not mix fictional examples with actual accident records.

![Actual local image input interface](screenshots/image-upload.webp)

![Fictional English test report](examples/synthetic-image-report-en.png)

![Actual Bengali local extraction and registration](screenshots/image-bn-registration.webp)

![Actual English cloud review before correction](screenshots/image-en-cloud-review.webp)

See [multimodal evidence and limitations](MULTIMODAL.md).

### 4. Record linkage and event consolidation

1. Open **Record Linkage** and select two registered mentions. Compare them using **Compare accident mentions**. Review date/time differences, location and vehicle similarity, district/category agreement, casualty differences, missing fields, model score and feature contributions.
2. A score at or above 0.93 suggests a match, not a confirmed duplicate. If required comparison information is missing, the system may refuse inference. Verify both original reports and decide whether they describe the same event. Different fictional/real records must not be merged.
3. Use **Create a new accident event** in the consolidation area for a verified new event. Select its mention(s), confirm consolidated values and record any conflicts. Link additional mentions to an existing event only after verifying they describe the same accident. The application does not automatically merge records or sum casualties across duplicate reports.
4. Open **Accident Database**. Inspect the unique accident event ID, linked source mentions, provenance and casualty qualifiers. Maintain distinct event and mention counts. General unlink/reassignment or event-edit functionality is not provided in this prototype.

![Recorded model comparison and signed feature contributions on an earlier test case](screenshots/linkage-explanation.webp)

### 5. Individual HFACS assessment (optional)

1. Open **HFACS Reference Manual** and review the five levels and evidence requirements of the 25-category provisional taxonomy.
2. Open **HFACS Assessment**, select a reviewed event and provide the required evaluator identifier. Inspect TF-IDF suggestions if useful: they are relevance signals, not causal findings.
3. Choose relevant factors and enter status, confidence, reasoning and source/evidence reference where required. The seven statuses are supported, hypothesis, reported_unverified, contradicted, assessed_absent, insufficient_information and not_applicable. Unassessed factors are distinct from negative judgments. Supported, reported-unverified, contradicted and assessed-absent judgments require evidence references.
4. Save the assessment with confirmation. Record influence relationships only where justified, with explicit reasoning and appropriate uncertainty. An empty relationship network is valid. Do not infer regulatory, organizational or supervisory causes from silence in a news report.

For the fictional railway pair, consider II08 (Technological environment) as a possible **hypothesis**, or record `insufficient_information` if technical evidence is lacking; the reported rail damage alone does not establish how it affected performance. III03 (Failure to correct known problems) cannot be inferred without evidence of prior knowledge. Use evidence references, preserve uncertainty and do not add a directed influence link unless it is justified. These are illustrative judgments, not expert-validated conclusions.

![Earlier TF-IDF HFACS suggestions screen](screenshots/hfacs-suggestions.webp)

### 6. Collaborative expert assessment (optional)

- In **Collaborative Expert Assessment**, use the native independent expert workspace. Choose an event, enter an evaluator ID and relevant professional profile, record consent, and assess the same factors independently of other evaluators. Evaluator IDs are labels, not private user accounts.
- Alternatively use the provided Google Forms generation workflow: select the event, generate/download the Apps Script, run it in your authorized Google account to create the form, collect independent responses with consent, export the response sheet as CSV and use the import interface. Validate mapping, event IDs, factor statuses, evidence and consent before saving. Do not provide confidential response data. No separate Google Forms API endpoint is required.
- Examine the assessment matrix and agreement analysis after independent collection. Nominal Krippendorff's alpha and percentage agreement require comparable shared units; sparse or nonoverlapping judgments can make agreement undefined or misleading. Developer tests used fictional judgments; independent expert validation was not completed for this capstone.

![Earlier synthetic agreement-analysis test (not genuine expert validation)](screenshots/expert-agreement.webp)

### 7. Factor networks and descriptive analytics

Open **Factor Network** to view co-occurrence and separately recorded directional influence relationships. Co-occurrence describes joint assessment, not causal effects. Open **Analytics** to inspect distributions of reviewed events by category, region, vehicle and time and summaries of casualty/assessment information. Interpret missingness and lower-bound counts explicitly. News-derived counts are not a national accident census, rates or exposure-adjusted risks.

![Earlier synthetic co-occurrence example](screenshots/factor-network.webp)

![Separate directed influence example](screenshots/directional-influence.webp)

![Earlier synthetic accident analytics](screenshots/accident-analytics.webp)

### 8. Export and preserve data

Open **Export Data**, inspect workbook contents, confirm authorization and download the research Excel workbook. It contains README, Accident Events, Source Mentions, HFACS Reviews, HFACS Assessments, HFACS Relationships, HFACS Matrix and HFACS Taxonomy. Consult [the data dictionary](data_dictionary.md). Export important results immediately: free Render runtime SQLite storage can be lost on spin-down/restart/redeployment. The research workbook can include other authorized users' records, so keep exports private. It is not a restorable database backup. HFACS is optional; accident data can be exported without performing it.

### Completion checklist

- [ ] Public demo opens without a key and the three backend cases return their expected result.
- [ ] Authorized workspace: source report discovered, manually entered or uploaded as an image, extracted and reviewed.
- [ ] Registered mention IDs recorded; event linkage decisions made explicitly.
- [ ] HFACS judgments saved with uncertainty, if selected.
- [ ] Excel downloaded and checked; all fictional records clearly distinguished from real reports.

See [API documentation](API.md), [system requirements and load test](LOAD_TEST.md) and [raw local benchmark results](examples/load-test-results.json), [CI pipeline evidence](CI_CD.md) for engineering verification.

## C. Troubleshooting and verification

- No search results: use a different event-specific phrase, verify date bounds, try the recent feed or manual entry. Do not interpret zero returned articles as zero accidents.
- Slow or unavailable cloud: check https://accidentlens-bd-backend-eu.onrender.com/health and reopen the frontend after startup. External API quotas can limit full workspace features.
- Access denied: use the correct environment-specific application key. Request cloud credentials from the developer; do not put them in repository issues, screenshots or public messages.
- Missing comparison information: retain unknown values and defer the decision rather than inventing data. In the public demo, the missing case explicitly illustrates this safeguard. Actual held-out false-negative model scores are reported in the README.
- The credential-free demo verifies a restricted workflow; the complete research workspace is available to authorized evaluators. No public keys, independent pilot results or formal scientific validation are claimed.
