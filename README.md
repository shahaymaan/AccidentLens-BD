# AccidentLens BD

**An Explainable AI-Powered Transportation Accident Data Generation and Collaborative HFACS Assessment Platform**

AI & ML Engineering Bootcamp — Ostad | Module 28: Capstone Project
Developer: **Shah Aymaan Ibtihal** | Version 1.0.0 | December 2026

[Live application](https://accidentlens-bd-frontend.onrender.com) · [API documentation (Swagger)](https://accidentlens-bd-backend-eu.onrender.com/docs) · [API guide](docs/API.md) · [Data dictionary](docs/data_dictionary.md) · [AI usage disclosure](ai_usage.md)

**Status:** Functional research prototype deployed on Render, with a credential-free public demo and a protected full research workspace.

## Evaluator access — start here

1. Open the [live application](https://accidentlens-bd-frontend.onrender.com).
2. Click **Launch public demo**; no access key or account is required. Choose **Record linkage & HFACS** to select a scenario and run the ML comparison, or **Multimodal extraction example** to inspect recorded Bengali/English image results and complete the human-verification exercise.
3. For the complete research workflow, select **Exit demo / Researcher sign in** and enter the authorized application access key.

**Access for evaluators:** AccidentLens BD provides a credential-free public demonstration featuring fictional accident reports and the actual trained machine learning model. The complete research workspace, including live news discovery, Gemini-powered extraction, accident database management and collaborative HFACS assessment, is protected to preserve research data integrity and API quotas. Authorized evaluators may contact the developer, Shah Aymaan Ibtihal, through Ostad or [GitHub](https://github.com/shahaymaan) to obtain the access key privately. I will share the application access key with authorized evaluators upon request; external provider keys are not shared.

The public demo uses prepared text extraction examples and recorded observations from the Bengali and English image tests, not live Gemini or Tavily calls. The image exercise explicitly distinguishes an unreported fatality count from zero. Its judgments and exports are session-only and never modify the shared research database. For detailed instructions covering both modes, see the [complete user and evaluator workflow](docs/WORKFLOW.md). Free hosting can introduce cold-start delays and loss of runtime records; export important results promptly.

**Evaluator quick start:** [Illustrated walkthrough, worked examples and expected outputs](docs/WORKFLOW.md#start-here-a-practical-evaluator-walkthrough). The illustrated walkthrough supports hands-on evaluation. No recorded demo video is submitted.

## 1. Problem and objectives

Transportation safety research in Bangladesh is constrained by limited access to structured accident records. Public news reports can supplement official sources, but converting them into consistent variables, identifying reports describing the same event and assessing possible contributing factors require substantial manual effort.

AccidentLens BD supports road, railway and railway level crossing accident research through bilingual information extraction, explainable supervised record linkage, researcher-controlled event consolidation, and optional Human Factors Analysis and Classification System (HFACS) assessment. It is a research-support tool, not an official accident investigation system or a nationally representative accident database.

## 2. Implemented features

| Module | Function |
|---|---|
| Public demo | No-key access to fixed fictional examples, actual trained-model inference, feature explanations, human review, limited HFACS judgments, synthetic Excel export, and recorded bilingual image-extraction evidence with a human-review exercise |
| News Discovery | Tavily-based targeted Prothom Alo search by category, date range and optional keywords; recent-feed fallback; candidate screening, previews, original links and session queue |
| AI Extraction | Gemini-assisted Bengali/English text and printed PNG/JPEG report image extraction into standardized variables; editable manual entry and researcher review |
| Record Linkage | Logistic regression matching score, nine input features, exact feature contributions and explicit human confirmation |
| Accident Database | Unique source, mention and event identifiers; source traceability, conflict notes and casualty qualifiers |
| HFACS | Versioned five-level taxonomy with 25 categories; individual judgments, evidence references, confidence and TF-IDF category suggestions |
| Collaborative Expert Assessment | Independent assessment workflow, Google Forms generation and CSV response import, assessment matrix and nominal Krippendorff's alpha |
| Analytics and networks | Accident summaries, factor co-occurrence and separately recorded expert-assessed influence relationships |
| Export Data | Excel workbook with eight worksheets; separate variable dictionary in `docs/data_dictionary.md` |

## 3. Architecture and technologies

```mermaid
flowchart TD
    U[Authorized researcher] --> F[Streamlit frontend]
    V[Public visitor] --> P[Session-only public demo]
    P -->|GET /demo/case; no key| Q[Fixed synthetic examples]
    Q --> M[Scikit-learn linkage model]
    P --> J[Synthetic Excel export]
    F -->|HTTP JSON / X-API-Key| B[FastAPI backend]
    B --> T[Tavily search and RSS/Atom feeds]
    B --> G[Gemini text and image extraction]
    B --> M[Scikit-learn linkage model]
    B --> H[HFACS taxonomy and TF-IDF suggestions]
    B --> D[(SQLite)]
    B --> L[Rotating application logs]
    X[Google Forms CSV] --> F
    F --> E[Excel export]
```

Python 3.12; Streamlit; FastAPI and Pydantic; Google Gemini (`gemini-3.5-flash-lite`); Tavily; NumPy, pandas and scikit-learn; joblib; SQLite; OpenPyXL; MLflow for local experiment tracking; Docker/Compose; Git/GitHub Actions; Render. The deployed model uses exact logistic regression contributions, not SHAP. Dependencies are pinned in the component Dockerfiles. GDELT and XGBoost were proposed but are not part of the delivered system.

### Repository structure

```text
.github/workflows/ci.yml  Automated build and test pipeline
backend/                 API, services, schemas, logging, security, taxonomy
  model_artifacts/       Packaged trained linkage model
frontend/                Streamlit interface and research workflows
scripts/                 Data processing, extraction, training, evaluation and tests
  track_linkage_experiments.py
  smoke_test_backend.py
docs/                    Requirements, data dictionary, API guide, workflow, screenshots
Dockerfile.backend       Backend runtime
Dockerfile.frontend      Frontend runtime
Dockerfile.ml            Model development environment
Dockerfile.tracking      Experiment tracking environment
docker-compose.yml       Integrated local application
ai_usage.md              AI assistance disclosure
```

## 4. Run locally with Docker Compose

Prerequisites: Git, Docker Desktop (or Docker Engine with Compose), internet access for initial builds and external API requests, and authorized Gemini and Tavily API keys. The packaged linkage model supports inference without retraining. The instructions below use Windows PowerShell.

```powershell
git clone https://github.com/shahaymaan/AccidentLens-BD.git
cd AccidentLens-BD
```

During final submission preparation the deployed application code is on `feature/cloud-deployment` (backend verification at `2b6e6c6`; public image-demo frontend merge `8f02b95`). If the final PR has not yet been merged, check out that branch; after merge use `main`.

```powershell
git switch feature/cloud-deployment
```

Create a private `.env` file in the repository root (replace placeholders):

```dotenv
GEMINI_API_KEY=YOUR_GEMINI_KEY
TAVILY_API_KEY=YOUR_TAVILY_KEY
ACCIDENTLENS_API_KEY=YOUR_PRIVATE_LOCAL_KEY_AT_LEAST_32_CHARACTERS
```

Generate a local shared access key of at least 32 characters once (requires Python 3 on the host). Store it privately in `.env`, replacing the placeholder, and reuse it across sessions. A shell variable overrides the `.env` value, so remove a stale shell variable before starting Compose.

```powershell
Remove-Item Env:ACCIDENTLENS_API_KEY -ErrorAction SilentlyContinue
# If a new key is needed, generate it privately and save it in .env once.
# python -c "import secrets; print(secrets.token_urlsafe(32))"
git check-ignore .env
docker compose config --quiet
docker compose up --build -d
docker compose ps
```

Open <http://localhost:8501>. Choose **Launch public demo** for the restricted example workflow, or use researcher access for live extraction and search. Copy the local key without printing it using `Set-Clipboard -Value ((docker compose exec -T backend python -c "import os; print(os.environ['ACCIDENTLENS_API_KEY'])").Trim())`, paste it into the sign-in field, and clear the clipboard afterwards. Keep the local key securely if reusing this setup in another terminal.

- Backend health: <http://localhost:8000/health>
- Interactive API reference: <http://localhost:8000/docs>
- OpenAPI schema: <http://localhost:8000/openapi.json>

Check logs and stop services:

```powershell
docker compose logs --tail=50 backend
docker compose exec backend tail -n 50 /app/logs/accidentlens.log
docker compose stop
```

Compose uses named volumes for the database and logs. Do not use `docker compose down -v` unless deliberately deleting these data. If default host ports are occupied, set `ACCIDENTLENS_BACKEND_PORT` and `ACCIDENTLENS_FRONTEND_PORT` in PowerShell before starting Compose; use the corresponding local URLs. The frontend communicates with `http://backend:8000` inside the Compose network.

## 5. Research workflow and usage

See [the complete step-by-step workflow](docs/WORKFLOW.md) for public demo navigation, independent manual entry, event creation, HFACS collaboration, and export. The following steps apply to the authorized research workspace.

1. **Sign in.** Open the local or live application and enter the corresponding application access key. Do not enter Gemini or Tavily credentials in the frontend.
2. **Discover reports.** Select Road, Railway, Level Crossing or All categories, choose a publication date range, and optionally enter Bengali/English/mixed keywords. Comma-separated phrases form one query, not independent searches. Open original articles, reject irrelevant/aggregate articles and add appropriate individual-accident reports to the queue. An unknown date does not confirm inclusion in the selected range.
3. **Extract information.** Open AI Extraction. Load a queued article or enter an independent manual report with source, language, URL, optional verified publication date and permitted article text. Search previews are incomplete; supplement them where authorized. Alternatively select **Image report**, upload a readable printed PNG/JPEG (up to 5 MiB) and optionally enter researcher context (not evidence). Confirm authorization and source review, then submit. See [multimodal guide](docs/MULTIMODAL.md).
4. **Review and register.** Correct extracted values against the source. Keep unknown values blank; enter zero only if explicitly reported. Use `minimum` for lower-bound casualty counts and `reported` for stated counts. Register the reviewed mention. Load the next queued article when ready. Queued articles and committed form edits are session-local.
5. **Link and consolidate.** Compare reports in Record Linkage, inspect the model score and feature contributions, then create a new event or link mentions to an existing reviewed event. Resolve conflicting information manually; do not sum casualties across reports of the same accident. A score is advisory. A report mentioning multiple separate accidents requires manual separation outside the current one-mention-per-report workflow.
6. **Assess HFACS (optional).** Consult the reference manual, choose a reviewed event, record evidence status, confidence, reasoning and source references. Suggestions only identify potentially relevant categories. Use the collaborative workspace for independent assessments or Google Forms CSV import. Agreement is meaningful only for independently rated common units; missing judgments are not negative judgments.
7. **Analyze and export.** Inspect accident summaries, factor co-occurrence and separately assessed influence networks. Export the authorized shared dataset as an Excel workbook and consult the data dictionary. Export before leaving the cloud session.

### Application screenshots

**Public landing page — credential-free entry and protected researcher access (cloud deployment).**

![Public entry](docs/screenshots/public-entry.webp)

**Public demonstration scenario selection (local integration test).**

![Public demo](docs/screenshots/public-demo.webp)

**News Discovery — candidate search and date warnings (local integration test).**

![News discovery](docs/screenshots/news-discovery.webp)

**Article queue — one active report and another awaiting extraction (local integration test).**

![Article queue](docs/screenshots/article-queue.webp)

**Manual Report — transferred source metadata and Bengali excerpt (local integration test).**

![Manual report](docs/screenshots/manual-report.webp)

**Successful cloud report registration (deployment smoke test).**

![Cloud registration](docs/screenshots/cloud-registration.webp)

## 6. Machine learning methodology and evaluation

The supervised task is binary classification: 1 = same accident, 0 = different accidents. It is not crash frequency, severity or causal prediction.

### Dataset and leakage control

Development data comprised 75 reports/mentions; 69 reviewed mentions assigned to 30 underlying events and six pending mentions excluded from labeled pairing. The reviewed mentions produced 2,346 possible pairs, of which 49 were positive. A two-day candidate window retained 327 pairs (49 positive, 278 negative), reducing comparisons by 86.06% while retaining every observed positive pair in this dataset.

Events were separated before pair construction: 22 training events (52 mentions, 271 candidate pairs, 39 positive) and eight held-out events (17 mentions, 56 candidate pairs, ten positive). Cross-split pairs were excluded. The test event selection followed a data audit, so the held-out set is not a pristine external sample. Connected-component Leave-One-Group-Out validation on the training pairs was used for threshold selection; folds were small and uneven.

### Features and models

Nine features: date difference (days), time difference (minutes), district match, upazila match, accident category match, location-string similarity, vehicle-set similarity, fatality difference and injury difference. Location similarity uses sequence matching and vehicles use Jaccard similarity. Missing values are handled through median imputation with missingness indicators; logistic regression additionally uses standardization. The final pipeline has 13 transformed features.

Compared majority and rule-based baselines, class-balanced logistic regression and class-balanced random forest. The rule baseline requires date difference ≤1 day, district/category agreement and either location similarity ≥0.45 or vehicle similarity ≥0.50. Logistic regression was selected before held-out evaluation: training out-of-fold F1 was 0.9600 at threshold 0.93, compared with random forest F1 0.8608 at threshold 0.72. Thresholds were selected on training out-of-fold scores, not tuned on the held-out set.

### Held-out candidate-pair results (n = 56)

| Model | Accuracy | Precision | Recall | F1 | TN | FP | FN | TP |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Majority (all negative) | 0.8214 | 0 | 0 | 0 | 46 | 0 | 10 | 0 |
| Rule-based baseline | 0.9643 | 1.0000 | 0.8000 | 0.8889 | 46 | 0 | 2 | 8 |
| Logistic regression (selected) | 0.9643 | 1.0000 | 0.8000 | 0.8889 | 46 | 0 | 2 | 8 |
| Random forest | 0.9464 | 1.0000 | 0.7000 | 0.8235 | 46 | 0 | 3 | 7 |

Both learned models recorded ROC-AUC and average precision (AP) of 1.0 on this small held-out candidate set; AP is a precision-recall summary, not necessarily trapezoidal PR-AUC. The rule and selected logistic model produced identical held-out hard classifications; the learned model adds continuous ranking and exact explanations rather than a demonstrated held-out classification improvement. Across all 136 held-out pairs (including candidate exclusions), logistic regression retained 8 true positives, 2 false negatives, 126 true negatives and 0 false positives. Two missed positive pairs had scores about 0.8417 and 0.5844, below the conservative 0.93 threshold. These results do not establish population-wide accuracy, calibrated probability or zero false positives in future data.

### Explainability and reproducibility

For transformed feature values z and coefficients β, each contribution is βᵢzᵢ; their sum plus the intercept yields the log-odds. The sigmoid reconstructs the matching score. Positive contributions increase the matching score; negative contributions decrease it. These are model explanations, not causal explanations of accidents. Human review is required even above the threshold. The saved joblib bundle is in `backend/model_artifacts/linkage_model.joblib`; load only trusted artifacts. Local experiments were tracked in MLflow. The scripts for preprocessing, training, validation, evaluation and artifact saving are included; raw reports, private datasets and local experiment files are excluded, so a clean clone supports inference but not full data-level reproduction without authorized training data.

## 7. API, data integrity and HFACS

See [API guide](docs/API.md) for endpoint methods, JSON request/response examples and authentication. The live machine-readable contract is <https://accidentlens-bd-backend-eu.onrender.com/openapi.json>.

SQLite separates source reports, mentions and consolidated events. Unique source URLs and explicit confirmation reduce duplicate registration and accidental event assignment. Source-level facts remain separate from consolidated event values. The five-level HFACS adaptation includes seven evidence statuses (supported, hypothesis, reported unverified, contradicted, assessed absent, insufficient information, not applicable); unassessed entries are distinct. TF-IDF scores are relevance suggestions, not probabilities or causal findings. Co-occurrence graphs describe joint assessed factors; directed relationships represent explicitly recorded evaluator judgments. Nominal Krippendorff's alpha is based on comparable units and is sensitive to sparse ratings.

Excel worksheets: README, Accident Events, Source Mentions, HFACS Reviews, HFACS Assessments, HFACS Relationships, HFACS Matrix, HFACS Taxonomy. HFACS is optional for accident data generation. See the separate [data dictionary](docs/data_dictionary.md).

## 8. Verification and deployment

Developer-led tests covered authentication, duplicate prevention, transaction behavior, model predictions/explanations, event linking, casualty integrity, Bengali/English extraction, discovery, queue progression, manual input protection, HFACS assessment/import/agreement, networks and export. The final discovery upgrade passed 18 controlled frontend/integration checks (8 queue and syntax/import checks, 5 registration/queue progression checks, 5 input-protection checks) and live extraction/registration smoke testing. These are functionality checks, not independent usability or research validation. Independent pilot testing was intentionally omitted before submission; no real expert agreement results are claimed. Google Forms import was tested locally.

The application is deployed as two Docker-based Render web services: the frontend and Frankfurt FastAPI backend, initially verified live at `7c925a9` on December 10, 2026, and updated with public demo merge `bd20a0b` on December 13, 2026; the subsequent multimodal release exposed `/extraction/image` and successfully processed an English fixture in the cloud. The cloud landing page and anonymous same-case inference were verified after the update. The frontend receives only the backend URL; backend credentials are stored as environment variables. Local Docker services are not required for cloud access. On Render, `/health` and `GET /demo/case` are public; research API calls require the shared application key. The three fixed public scenarios were tested locally: same-event score 0.9999217, different-event score 0.1983174 (threshold 0.93), and insufficient information rejected without a prediction. Unauthenticated `/reports` and `/events` returned HTTP 401 locally. The deployed same-event score matched the local result. Public-demo HFACS and workbook UI checks have not been independently confirmed in the recorded outputs. The public image-example extension was merged at `8f02b95`; local Bengali browser rendering was verified. Its English review exercise and final cloud frontend verification are separate release checks. Backend logs rotate at 1 MiB with three backups and record operational metadata. Raw logs, credentials and local databases are ignored by Git. No paid services were required during development; usage is constrained by free quotas.

### Automated CI and multimodal verification

GitHub Actions builds both Docker images, starts isolated Compose services and runs syntax, health, real uncached linkage, explanation, authentication and invalid-input checks on pushes and pull requests. Run #4 passed in 56 seconds at commit `2b6e6c6`, after fixing transient startup connection resets. See [CI documentation](docs/CI_CD.md) and [Actions history](https://github.com/shahaymaan/AccidentLens-BD/actions). Render deployment remains manual; no production auto-deploy is configured.

![Successful integrated GitHub Actions run](docs/screenshots/ci-success.webp)

The protected `POST /extraction/image` route uses Gemini to process a printed report image plus optional non-evidentiary text context. The Bengali fictional fixture was extracted and registered locally; the English fixture reached human review on the deployed application. The English review displayed fatalities = 0, qualifier = reported even though the fixture said fatalities were not reported. Correct the count and qualifier to unknown before registration. This is an observed review-stage error, not a claim of perfect recognition. The screenshot alone does not isolate whether the error arose in model output or form handling. See [multimodal walkthrough and observed results](docs/MULTIMODAL.md).

![Cloud English image extraction awaiting review; fatality value requires correction](docs/screenshots/image-en-cloud-review.webp)

### Local load test and provisional resource estimate

On December 13, 2026, a warm-cache benchmark of the fixed public-demo GET endpoint ran 1, 5 and 10 concurrent local clients for approximately 10 seconds each. The `build_demo_case` function caches each fixed scenario; repeated requests test HTTP handling, validation and serialization of a cached model result, not fresh inference throughput. The frontend was idle; external API calls and database writes were not exercised.

| Clients | Requests | Success/s | Mean ms | P95 ms | Errors | Backend sampled peak RAM (MiB) |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 1,145 | 114.49 | 8.72 | 28.45 | 0 | 162.1 |
| 5 | 4,592 | 458.17 | 10.90 | 28.53 | 0 | 162.8 |
| 10 | 6,455 | 644.36 | 15.50 | 32.28 | 0 | 163.4 |

12,192 successful requests, no failures observed. Host Intel Core i7-13650HX (14 physical cores, 20 logical processors), 15.71 GiB RAM; Docker 20 logical CPUs and 7.61 GiB RAM. Sampled peak backend CPU was 109.21% (100% is approximately one logical CPU); the idle frontend sampled peak RAM was 145.3 MiB. Provisional sizing for the measured workload: 2 logical CPUs and 1 GiB container-engine RAM, not a verified minimum or full-system capacity recommendation. No dedicated GPU is required by the CPU-based linkage implementation. See [load-test report](docs/LOAD_TEST.md), [raw results](docs/examples/load-test-results.json) and [reproduction script](scripts/load_test.py). The five-client run had a maximum latency of 862.15 ms despite a P95 of 28.53 ms. Brief runs and sparse sampling cannot establish sustained performance or cloud capacity.

## 9. Limitations and future work

- Discovery is not exhaustive: active search is limited to Prothom Alo, category relevance varies, search-provider publication dates can be missing or inaccurate, and the recent-feed fallback does not implement historical filters. In one broad Road search only 1 of 9 candidates was judged suitable for a single event. Level Crossing search remained particularly weak. Verify original sources and consider selection bias.
- News excerpts are not full articles. Process only authorized text and preserve source attribution. AI extraction accuracy has not been formally measured against an independent gold standard; review all outputs.
- Small, nonrepresentative, AI-assisted/human-reviewed linkage dataset; external validation, broader sampling and improved candidate generation are needed. No automatic merge, no general unlink/reassignment or event-edit workflow is provided.
- The extended HFACS taxonomy and suggestions require expert validation; news evidence is often insufficient for organizational or regulatory factors. No causal inference or independently validated agreement is claimed.
- Free Render runtime SQLite and log files are ephemeral; records can disappear on idle spin-down, restart or deploy. Queues/committed widget edits are session-local. Export authorized results promptly. The public demo is intentionally restricted; it is not a substitute for full end-to-end live extraction testing. Shared key and evaluator identifiers do not provide per-user authorization or private expert accounts; avoid confidential data. Separate accounts, persistent storage, source licensing review, quota controls and independent testing are future priorities.
- CI automates builds and smoke tests, not production deployment. Image extraction has only two controlled example checks; handwriting, degraded scans and accident photographs are not validated. The local cached-endpoint load test is documented; uncached inference load testing, live full-workflow and cloud load testing remain future work. The recorded demo video is not submitted. Raw training material is not included in the public repository.

## 10. Project documentation

- [System requirements](docs/requirements.md) (original planning document; the delivered scope and deviations are described above)
- [API guide](docs/API.md)
- [Complete user and evaluator workflow](docs/WORKFLOW.md)
- [Data dictionary](docs/data_dictionary.md)
- [AI usage disclosure](ai_usage.md)
- [Load testing and resource estimate](docs/LOAD_TEST.md)
- [CI pipeline and test evidence](docs/CI_CD.md)
- [Multimodal extraction and test evidence](docs/MULTIMODAL.md)
- [Final capstone report (PDF)](docs/Final_Capstone_Report.pdf)

Git history records incremental feature development, testing, branch integration and deployment. AccidentLens BD is intended for academic research and educational demonstration; it does not replace official investigation or establish liability.
