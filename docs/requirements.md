
# AccidentLens BD — System Requirements

## 1. Project Scope

AccidentLens BD is an AI-assisted transportation accident data
generation and collaborative HFACS assessment platform for Bangladesh.

The initial application will cover three accident categories:

- Road accidents
- Railway accidents
- Railway level crossing accidents

The system will support research and accident assessment rather
than replace official accident investigations.

## 2. Functional Requirements

| ID | Module | Requirement |
|---|---|---|
| FR-01 | News discovery | Discover relevant accident reports from approved public sources using user-defined dates and accident categories. |
| FR-02 | Data import | Support manual URL or data import when automated discovery is unavailable. |
| FR-03 | Information extraction | Extract relevant accident information from Bengali and English reports. |
| FR-04 | Standardization | Convert extracted information into consistent English research variables. |
| FR-05 | Duplicate detection | Use a trained ML model to identify reports describing the same accident. |
| FR-06 | Explainability | Explain individual duplicate detection predictions using relevant model features. |
| FR-07 | Human verification | Allow users to review, correct, merge or separate accident records. |
| FR-08 | Data provenance | Preserve source URLs, publication dates, conflicting information and verification status. |
| FR-09 | Excel export | Generate structured, research-ready accident datasets with a variable codebook. |
| FR-10 | HFACS assessment | Support individual assessment using a configurable five-level HFACS framework. |
| FR-11 | AI-assisted HFACS | Suggest potentially relevant HFACS categories without automatically establishing causation. |
| FR-12 | Expert assessment | Support independent expert evaluation through Google Forms and response import. |
| FR-13 | Agreement analysis | Evaluate agreement among independent expert assessments. |
| FR-14 | Accident analytics | Visualize accident patterns by category, vehicle, region and time. |
| FR-15 | HFACS networks | Visualize factor co-occurrence and expert-assessed influence relationships separately. |

## 3. Non-Functional Requirements

| ID | Requirement | Description |
|---|---|---|
| NFR-01 | Usability | Provide a clear and user-friendly interface. |
| NFR-02 | Reliability | Handle invalid inputs, missing information and source failures. |
| NFR-03 | Transparency | Distinguish reported facts, model predictions, hypotheses and expert judgments. |
| NFR-04 | Privacy | Protect credentials, confidential records and expert identities. |
| NFR-05 | Data integrity | Preserve unique accident IDs and prevent inappropriate record merging. |
| NFR-06 | Maintainability | Use modular Python code, consistent naming and documentation. |
| NFR-07 | Reproducibility | Maintain versioned code, dependencies and ML experiment records. |
| NFR-08 | Logging | Record application events and errors without exposing sensitive data. |
| NFR-09 | Portability | Support execution using Docker and Docker Compose. |
| NFR-10 | Accessibility | Provide a publicly accessible deployed application. |
| NFR-11 | Affordability | Use free and open-source tools or available free-tier services. |

## 4. Machine Learning Requirements

The primary ML task is supervised binary classification for
cross-source accident record linkage.

Target variable:

- 1: Same accident
- 0: Different accidents

Candidate models:

- Logistic Regression
- Random Forest
- XGBoost

Evaluation requirements:

- Rule-based baseline comparison
- Precision
- Recall
- F1-score
- Precision-recall curve and PR-AUC
- Confusion matrix
- Explainability
- Failure-case analysis

Training and testing datasets must be separated by underlying
accident events before constructing report pairs to prevent
data leakage.

False-positive matches require particular attention because
incorrect merging can distort accident statistics.

## 5. Research Ethics and Data Quality

- Use only permitted public data.
- Exclude confidential accident investigation records.
- Preserve source references and evidence traceability.
- Distinguish missing information from confirmed zero values.
- Do not treat newspaper agreement as official verification.
- Do not interpret HFACS associations as proven causation.
- Obtain informed consent from expert evaluators.
- Protect private expert responses and personal information.

HFACS assessment must remain optional. Users must be able to
generate and export accident datasets without conducting HFACS
analysis.

## 6. Acceptance Criteria

The initial application will be considered functional when:

- Users can discover or import permitted accident reports.
- Bengali and English reports can be processed into structured data.
- An evaluated ML model can identify potential duplicate records.
- Users can understand and review model predictions.
- Accident records can be corrected and exported to Excel.
- Individual and expert HFACS assessment workflows are supported.
- Accident analytics and HFACS networks can be displayed.
- The frontend, backend and ML system operate together.
- Docker Compose can start the complete application.
- The deployed application is accessible through a public URL.

## 7. Development Constraints

- Individual capstone project.
- Submission deadline: December 13, 2026, 11:59 PM.
- Additional software budget: BDT 0.
- Initial implementation will focus on a functional pilot system.
- Data availability, source permissions and hosting limitations
  must be evaluated before implementation decisions are finalized.

## 8. Submission Deliverables

- Project proposal (1–2 pages)
- GitHub repository with meaningful commit history
- README and setup instructions
- API documentation
- ML methodology and evaluation results
- Usage instructions and screenshots
- Docker and Docker Compose configuration
- Working public deployment
- AI usage disclosure
- Final report (3–5 pages)
- Demonstration video under two minutes

Optional components:

- CI/CD pipeline
- System requirements estimation and load testing
- Multimodal functionality

## 9. Document Status

Version: 0.1
Date: December 4, 2026
Status: Preliminary requirements

Requirements will be refined following the public data source
audit and technical feasibility assessment.
