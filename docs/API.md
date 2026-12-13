# AccidentLens BD — API guide

Version 1.0.0 | Verified against the deployed OpenAPI contract on December 13, 2026.

Base URLs: local `http://localhost:8000`; cloud `https://accidentlens-bd-backend-eu.onrender.com`. [Interactive Swagger documentation](https://accidentlens-bd-backend-eu.onrender.com/docs) · [OpenAPI JSON](https://accidentlens-bd-backend-eu.onrender.com/openapi.json). JSON examples below are synthetic illustrations, not recorded API responses or real accidents.

## Authentication

Protected endpoints require `X-API-Key: <ACCIDENTLENS_API_KEY>`; health and `GET /demo/case` are public. Authorized evaluators may request the research access key privately from Shah Aymaan Ibtihal through Ostad or [GitHub](https://github.com/shahaymaan). Use the matching local or cloud application key (minimum 32 characters); never send the Gemini or Tavily key as this header. Swagger's Authorize control accepts the application key. The root path `/` is not an endpoint. Avoid publishing keys, private payloads or database contents.

PowerShell example (local Compose session; use the cloud URL and privately supplied cloud key when testing Render):

```powershell
$base = 'http://localhost:8000'
$localKey = (docker compose exec -T backend python -c "import os; print(os.environ['ACCIDENTLENS_API_KEY'])").Trim()
$headers = @{'X-API-Key' = $localKey}
Invoke-RestMethod -Uri "$base/health"
Invoke-RestMethod -Uri "$base/events?limit=10&offset=0" -Headers $headers
```

## Endpoint inventory

| Method | Path | Input | Success |
|---|---|---|---|
| GET | `/health` | None | 200 HealthResponse |
| GET | `/demo/case` | case (optional) | 200 synthetic example object |
| GET | `/discovery/search` | None | 200 DiscoveryResponse |
| POST | `/discovery/web-search` | WebDiscoveryRequest | 200 candidate result object |
| POST | `/extraction/extract` | ExtractionRequest | 200 ExtractionResponse |
| POST | `/extraction/image` | ImageExtractionRequest | 200 ExtractionResponse |
| POST | `/linkage/predict` | LinkageRequest | 200 LinkageResponse |
| POST | `/linkage/compare` | ComparisonRequest | 200 ComparisonResponse |
| POST | `/reports/register` | RegistrationRequest | 201 RegistrationResponse |
| GET | `/reports` | limit, offset | 200 RegisteredMention array |
| POST | `/events/create` | EventCreationRequest | 201 EventCreationResponse |
| GET | `/events` | limit, offset | 200 RegisteredEvent array |
| POST | `/events/link` | EventLinkRequest | 200 EventCreationResponse |
| GET | `/hfacs/taxonomy` | None | 200 taxonomy object |
| POST | `/hfacs/suggest` | HFACSSuggestionRequest | 200 HFACSSuggestionResponse |
| POST | `/hfacs/reviews` | HFACSReviewRequest | 201 HFACSReviewRecord |
| GET | `/hfacs/reviews` | event_id (optional), limit, offset | 200 HFACSReviewRecord array |

There are 17 operations on 16 paths (two methods on `/hfacs/reviews`). List endpoints use `limit=100` by default (1–500), `offset=0` (nonnegative). Excel export, analytics, agreement and Google Forms CSV processing are frontend workflows, not separate HTTP endpoints.

## Public demonstration (no authentication)

The public image examples are frontend-only recorded evidence and a session-only review exercise. No additional API endpoint or anonymous Gemini call is used.

`GET /demo/case?case=same` has no body. The optional `case` query parameter accepts `same` (default), `different`, or `missing`. No arbitrary report input is accepted. The response contains `case`, `data_origin`, `expected`, `reports`, `features`, `linkage`, `comparison_rejected`, `taxonomy_version`, and `taxonomy`. It includes two fictional report texts with prepared structured mentions, nine comparison features, the actual trained-model output with contributions (or a rejection), and the 25-category taxonomy. Results are cached for these three fixed cases. No research database or external AI/search API is called.

```powershell
Invoke-RestMethod -Uri "$base/demo/case?case=same"
```

[Complete JSON response example from the local test](examples/demo-case-same.json). Observed results at threshold 0.93:

| Case | Score | Prediction / behavior |
|---|---:|---|
| same | 0.9999217252984854 | 1 — Suggested match |
| different | 0.19831739645299293 | 0 — Match not established |
| missing | null | Comparison rejected: missing date difference and location similarity |

For `missing`, `linkage` is null and `comparison_rejected` contains the reason. Invalid case values return 422; demo service failure returns 503. Demo judgments and synthetic workbook export are handled in the frontend session, not via write endpoints. All other research endpoints remain protected.

## 1. Health and discovery

`GET /health` response:

```json
{"status":"healthy","service":"AccidentLens BD API","version":"1.0.0"}
```

`POST /discovery/web-search` request:

```json
{
  "category": "Level Crossing",
  "start_date": "2024-01-01",
  "end_date": "2026-12-10",
  "keywords": "রেলগেটে ট্রেনের ধাক্কা",
  "max_results": 10
}
```

Required dates are ISO dates and start must not exceed end. Category options are `Road`, `Railway`, `Level Crossing`, `All categories` (default). Keywords optional, maximum 150 characters. `max_results` default 10, range 1–20. Each request uses a basic Tavily search. Example response (empty candidates to illustrate structure):

```json
{
  "provider": "Tavily",
  "source": "Prothom Alo",
  "query": "রেলক্রসিংয়ে ট্রেনের ধাক্কা রেলগেটে ট্রেনের ধাক্কা",
  "criteria": {"category":"Level Crossing","start_date":"2024-01-01","end_date":"2026-12-10","keywords":"রেলগেটে ট্রেনের ধাক্কা","max_results":10},
  "retrieved_at": "2026-12-10T01:00:00+00:00",
  "returned_results": 0,
  "total_candidates": 0,
  "keyword_matched_candidates": 0,
  "credits_used": 1,
  "dated_candidates": 0,
  "undated_candidates": 0,
  "candidates": []
}
```

Nonempty candidates contain `source`, `language`, `title`, `source_url`, `publication_date`, `date_status`, `published_raw`, `preview`, `search_score`, `keyword_match`, `requested_category`, `retrieved_at`, and `discovery_status`. Date status is `within_range` for available dates accepted by filtering and `requires_verification` for unknown dates. Search score and keyword match are not proof of accident relevance. Candidate date metadata still requires verification; previews are incomplete. The OpenAPI response schema for this endpoint is untyped; the fields above follow the implemented service.

`GET /discovery/search` checks configured Prothom Alo and bdnews24 feeds. Example response:

```json
{"sources":[{"source":"Prothom Alo","status":"success","feed_format":"RSS","available_articles":50,"candidate_articles":0,"error_type":null}],"total_candidates":0,"candidates":[]}
```

Feed candidates include source, language, title, source_url, published_raw and discovery_status. It is not a historical search. The upgraded frontend fallback displays only Prothom Alo.

## 2. Bilingual extraction and registration

`POST /extraction/extract` takes article text (1–20,000 characters):

```json
{"article_text":"Fictional example: A bus collided with a truck in Bogura on 1 December 2026 at 09:15. Two people were reported injured. Fatalities were not stated."}
```

Illustrative extraction response (the nested `accident` object defines the full AccidentMention structure):

```json
{
  "model_name":"gemini-3.5-flash-lite",
  "annotation_status":"pending",
  "accident":{
    "accident_date":"2026-12-01","accident_time":"09:15",
    "division":null,"district":"Bogura","upazila":null,"location":null,
    "accident_category":"Road","accident_type":"Collision",
    "vehicle_types":["Bus","Truck"],
    "fatalities":null,"fatality_qualifier":null,
    "injuries":2,"injury_qualifier":"reported",
    "reported_factors":[],"evidence_notes":"Fictional example only. Fatalities unknown."
  }
}
```

All 15 AccidentMention keys are required, though most scalar values may be null. Dates use YYYY-MM-DD; times HH:MM in Bangladesh local time. Category is Road/Railway/Level Crossing or null. Casualty counts are nonnegative integers or null; qualifiers are reported/minimum or null. Counts and qualifiers must agree in availability. Lists use arrays, not delimited strings. Unknown is JSON null, not zero.

### Image report extraction (protected)

`POST /extraction/image` accepts JSON with `image_base64` (standard base64 of the PNG/JPEG bytes), `mime_type` (`image/png` or `image/jpeg`), `article_context` (optional, at most 20,000 characters; context is not evidence), and `confirmed: true`. Decoded size must be 1 byte to 5 MiB; the route checks the file signature and rejects invalid base64, mismatched formats, or an unreadable/in-scope category not established by extraction. Do not send a data-URI prefix. The actual image is sent to Gemini but not stored by AccidentLens BD. The response uses the same `ExtractionResponse` contract as text extraction, with an image-assisted evidence note. Example using the repository fixture and the private application header (PowerShell, `$base` and `$headers` configured as above):

```powershell
$imagePayload = @{
    image_base64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes((Resolve-Path 'docs/examples/synthetic-image-report-en.png').Path))
    mime_type = 'image/png'
    article_context = ''
    confirmed = $true
} | ConvertTo-Json
Invoke-RestMethod -Method Post -Uri "$base/extraction/image" -Headers $headers -ContentType 'application/json' -Body $imagePayload
```

Illustrative **review-corrected** response for that fixture (not the raw observed AI result):

```json
{"model_name":"gemini-3.5-flash-lite","annotation_status":"pending","accident":{"accident_date":"2026-12-01","accident_time":"09:30","division":null,"district":"Cumilla","upazila":null,"location":"Sample Level Crossing","accident_category":"Level Crossing","accident_type":"Collision","vehicle_types":["Passenger train","Car"],"fatalities":null,"fatality_qualifier":null,"injuries":2,"injury_qualifier":"reported","reported_factors":[],"evidence_notes":"Image-assisted extraction; verify against the original report. Fictional test fixture; cause unknown."}}
```

HTTP 401 for missing/invalid app key, 422 for invalid input or no readable in-scope accident established, 502 for provider/extraction failure, and 503 for temporary provider unavailability. In the actual English cloud review, the displayed fatality count was zero although the source did not report fatalities. Clear it and set its qualifier to Unknown before registration. See [test evidence](MULTIMODAL.md).

After reviewing the AI output, `POST /reports/register` with:

```json
{
  "source":"Synthetic API example", "language":"en",
  "source_url":"https://example.com/synthetic-accident-01", "publication_date":"2026-12-01",
  "accident":{
    "accident_date":"2026-12-01","accident_time":"09:15",
    "division":null,"district":"Bogura","upazila":null,"location":null,
    "accident_category":"Road","accident_type":"Collision","vehicle_types":["Bus","Truck"],
    "fatalities":null,"fatality_qualifier":null,"injuries":2,"injury_qualifier":"reported",
    "reported_factors":[],"evidence_notes":"Fictional example only."
  }
}
```

Source (1–200 characters), language (`bn`/`en`), valid URL and accident object are required; publication date optional/null. Registration returns 201:

```json
{"report_id":"R-example","mention_id":"M-example","annotation_status":"pending","requires_human_review":true}
```

Identifiers shown here are placeholders. Re-registering a URL can return 409. `GET /reports` returns an array of records with report_id, mention_id, event_id (nullable), source, language, source_url, publication_date, retrieved_at, accident and annotation_status.

## 3. Explainable record linkage

`POST /linkage/predict` takes all nine pairwise features:

```json
{
  "date_difference_days":0,"time_difference_minutes":10,
  "district_match":1,"upazila_match":null,"category_match":1,
  "location_similarity":0.85,"vehicle_similarity":1.0,
  "fatality_difference":null,"injury_difference":0
}
```

Differences are nonnegative; binary match features use 0/1; similarities range 0–1. Null is allowed for unavailable comparison values, subject to runtime checks. The model is intended for candidate pairs within two days, with sufficient core comparison data. Missing required comparisons or dates outside the window can be rejected rather than forced into a score.

`POST /linkage/compare` accepts `{ "mention_a": <AccidentMention>, "mention_b": <AccidentMention> }` (each a complete JSON object using the extraction schema). It generates the pair features and invokes the same model. Response: `features` (LinkageRequest) and `linkage` (LinkageResponse).

LinkageResponse fields: `model_version`, `matching_score` (0–1), `threshold` (0.93 for deployed model), `prediction` (0/1), `recommendation`, `intercept`, `log_odds`, `contributions`, `requires_human_review`. For example, a contribution item has the following shape (illustrative numbers):

```json
{"feature":"district_match","transformed_value":1.1,"coefficient":0.5,"contribution":0.55}
```

The full response contains all transformed feature contributions. Their sum plus the intercept gives log_odds; sigmoid(log_odds) gives matching_score. Scores are not calibrated probabilities. No prediction automatically registers or merges an event.

## 4. Create and link accident events

`POST /events/create` after human review:

```json
{
  "mention_ids":["M-example"],
  "accident":{
    "accident_date":"2026-12-01","accident_time":"09:15",
    "division":null,"district":"Bogura","upazila":null,"location":null,
    "accident_category":"Road","accident_type":"Collision","vehicle_types":["Bus","Truck"],
    "fatalities":null,"fatality_qualifier":null,"injuries":2,"injury_qualifier":"reported"
  },
  "conflict_notes":null,"confirmed":true
}
```

Use actual registered mention IDs. The event accident object has the same keys as AccidentMention except reported_factors and evidence_notes; category must be nonnull. Mention list 1–100 unique IDs. Response 201:

```json
{"event_id":"A-example","mention_ids":["M-example"],"verification_status":"reviewed"}
```

`POST /events/link` adds newly reviewed mentions to an existing reviewed event:

```json
{"event_id":"A-example","mention_ids":["M-other-example"],"review_notes":"Human review confirms both mentions refer to the same fictional event.","confirmed":true}
```

Review notes required (1–5000 characters). Response 200 has EventCreationResponse shape. Linking does not automatically overwrite consolidated casualties or event values. Existing assignments are protected. `GET /events` returns an array containing event_id, accident, verification_status, conflict_notes, supporting_report_count and linked_mention_count.

## 5. HFACS endpoints

`GET /hfacs/taxonomy` returns the versioned taxonomy (five levels, 25 factors). Use actual factor identifiers and the returned taxonomy version.

`POST /hfacs/suggest`:

```json
{"event_id":"A-example","additional_observations":"Fictional wet road observation.","top_k":5}
```

Event ID required (1–100 characters); observations max 20,000; top_k 1–25, default 5. Response contains event_id, taxonomy_version, method, suggestions and requires_human_review. Each suggestion has factor_id, name, level, relevance_score, definition, evidence_required and question. Relevance is not causation.

`POST /hfacs/reviews` example (use real event and valid factor IDs returned by taxonomy; the ID below is a placeholder):

```json
{
  "event_id":"A-example","evaluator_id":"EXAMPLE-001",
  "assessment_mode":"individual","collection_method":"manual",
  "taxonomy_version":"1.0.0","consent":true,
  "assessments":[{
    "factor_id":"REPLACE_WITH_FACTOR_ID",
    "evidence_status":"insufficient_information","confidence":"high",
    "reasoning":"The fictional source does not provide evidence for this factor.",
    "evidence_reference":null
  }],
  "relationships":[],"confirmed":true
}
```

Assessment mode individual/independent_expert; collection method manual/google_forms. Optional profile fields: professional_role, expertise, years_experience, transport_modes, hfacs_experience, additional_observations. Supply 1–25 distinct assessments with reasoning and appropriate references; supported, reported_unverified, contradicted and assessed_absent require evidence references. Evidence statuses: supported, hypothesis, reported_unverified, contradicted, assessed_absent, insufficient_information, not_applicable. Confidence low/medium/high. Optional relationships (up to 100) carry source_factor_id, target_factor_id, confidence and reasoning and require valid assessed factors. Consent and confirmation must be provided. Review response (201) returns the stored review with review_id and created_at, plus assessment/profile fields (not the transient confirmation flag). `GET /hfacs/reviews?event_id=A-example&limit=100&offset=0` returns matching reviews as a JSON array. Independent expert IDs are labels, not authenticated accounts.

## 6. Errors and operational behavior

| HTTP status | Meaning |
|---|---|
| 401 | Missing or invalid application key |
| 404 | Requested record not found (or undefined route) |
| 409 | Duplicate registration or conflicting event assignment |
| 422 | Invalid request or domain validation failure |
| 500 | Unexpected server failure |
| 502/503 | Upstream failure, quota/unavailability or missing configuration, depending on endpoint |

Validation responses may contain a `detail` array with field locations/messages; handled errors often use a string `detail`. Do not retry write operations blindly after network failure: inspect existing records first. Render can cold-start or lose temporary data. Backend logs record method, route, status and duration without intentionally logging credentials or raw article bodies. See live Swagger/OpenAPI for complete field constraints and schemas.
