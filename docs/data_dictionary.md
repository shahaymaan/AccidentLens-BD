# AccidentLens BD — Data Dictionary

## 1. Database Structure

The database consists of three interconnected entities:

- Source reports: One row per newspaper article.
- Accident mentions: One row per distinct accident described in an article.
- Accident events: One row per consolidated accident event.

Multiple reports may describe the same accident.
One report may also describe multiple accidents.

## 2. Source Reports

| Variable | Data Type | Description |
|---|---|---|
| report_id | String | Unique source report identifier |
| source | String | Newspaper or information provider |
| language | Categorical | bn or en |
| source_url | String | Original article URL |
| publication_date | Date | Article publication date |
| retrieved_at | Datetime | Date and time of data retrieval |

## 3. Accident Mentions

| Variable | Data Type | Description |
|---|---|---|
| mention_id | String | Unique accident mention identifier |
| report_id | String | Associated source report |
| event_id | String | Accident event identifier assigned after review |
| accident_date | Date | Date of accident occurrence |
| accident_time | Time | Reported local accident time |
| division | Categorical | Administrative division |
| district | Categorical | Administrative district |
| upazila | Categorical | Administrative upazila |
| location | String | Specific accident location |
| accident_category | Categorical | Road, Railway or Level Crossing |
| accident_type | Categorical | Reported accident mechanism |
| vehicle_types | Multi-value | Involved vehicle types |
| fatalities | Integer | Reported number of deaths |
| injuries | Integer | Reported number of injured persons |
| reported_factors | Text | Factors reported by the source |
| evidence_notes | Text | Researcher's factual annotations |
| annotation_status | Categorical | pending, reviewed or uncertain |

## 4. Unique Accident Events

Each consolidated event will contain:

- Unique event identifier
- Consolidated accident characteristics
- Associated accident mentions
- Number of supporting source reports
- Record linkage verification status
- Data conflict indicators

Original source-level values must be retained.

## 5. Accident Categories

### Road

Accidents involving road traffic without direct railway
involvement.

### Railway

Railway accidents excluding road-rail level crossing accidents.

### Level Crossing

Accidents involving rail traffic at a road-rail crossing.

These categories are mutually exclusive for the initial dataset.

## 6. Data Standardization Rules

- Use YYYY-MM-DD for dates.
- Use HH:MM in 24-hour format for local accident times.
- Use Bangladesh local time where applicable.
- Standardize categorical variables in English.
- Preserve the original source language code.
- Separate multiple vehicle types using semicolons.
- Store casualty counts as non-negative integers.
- Represent unknown values using blank fields or null.
- Never replace missing casualty information with zero.
- Do not substitute publication dates for unknown accident dates.
- Retain conflicting source information.
- Assign reference event IDs through human review.

## 7. Machine Learning Considerations

Duplicate detection will operate on pairs of accident mentions.

Target variable:

- 1: Both mentions describe the same accident.
- 0: Mentions describe different accidents.

Uncertain pairs will not receive definitive training labels.

Potential comparison features include:

- Accident date difference
- Accident time difference
- District agreement
- Upazila agreement
- Location similarity
- Accident category agreement
- Vehicle type similarity
- Fatality count difference
- Injury count difference

Event identifiers are reference labels and must not be used
as model input features.

Training and testing data will be separated by underlying
accident events before generating report pairs.

## 8. Research Limitations

- Newspaper coverage is incomplete and may be selective.
- Reported accident characteristics may contain errors.
- Casualty counts may change over time.
- Source agreement does not establish official verification.
- Reported factors do not establish causation.
- HFACS assessments will be stored separately.
- Descriptive findings represent the collected sample,
  not necessarily all accidents in Bangladesh.

## 9. Document Status

Version: 0.1
Date: December 4, 2026

The schema will be refined following pilot data collection.