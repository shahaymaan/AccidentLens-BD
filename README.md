
# AccidentLens BD

### An Explainable AI-Powered Transportation Accident Data Generation and Collaborative HFACS Assessment Platform

AI & ML Engineering Bootcamp — Ostad  
Module 28: Capstone Project

**Developer:** Shah Aymaan Ibtihal  
**Development started:** December 4, 2026  
**Project status:** Under development

## Problem Statement

Transportation safety research in Bangladesh faces limited access to structured accident databases. Public news reports provide valuable supplementary information, but manual data extraction, duplicate identification, and contributing-factor assessment are time-consuming and susceptible to inconsistencies.

## Proposed Solution

AccidentLens BD is a proposed AI-assisted web application designed to discover, extract, standardize, and consolidate transportation accident information from approved public sources in Bangladesh.

The application will cover:

- Road accidents
- Railway accidents
- Railway level crossing accidents

It will also support human verification, research-ready Excel export, and collaborative Human Factors Analysis and Classification System (HFACS) assessment.

## Project Objectives

1. Extract and standardize accident information from publicly available news reports.
2. Develop an explainable ML model for cross-source duplicate detection and accident record verification.
3. Generate research-ready Excel datasets with source references and data quality indicators.
4. Implement a five-level HFACS framework supporting individual and independent expert assessments through Google Forms.
5. Visualize accident patterns, HFACS factor co-occurrence, and expert-assessed influence networks.

## Target Users

- Transportation safety researchers
- Transportation engineers
- Undergraduate and postgraduate students
- Accident investigation professionals
- Road safety organizations
- Transport planners and policymakers

## Proposed Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| Frontend | Streamlit |
| Backend | FastAPI |
| Machine learning | Scikit-learn |
| NLP | Bilingual text processing and rule-based extraction |
| Explainable AI | SHAP |
| Experiment tracking | MLflow |
| News discovery | GDELT |
| Expert assessment | Google Forms |
| Visualization | Plotly and NetworkX |
| Excel export | OpenPyXL |
| Containerization | Docker and Docker Compose |
| Version control | Git and GitHub |
| Deployment | Render or equivalent free hosting |

## Proposed Machine Learning Approach

The primary machine learning task is binary classification for cross-source accident record linkage.

- Class 1: Two records describe the same accident.
- Class 0: Two records describe different accidents.

Candidate models include Logistic Regression, Random Forest, and XGBoost.

Model performance will be compared against a simple rule-based baseline using appropriate classification metrics and failure-case analysis.

## Data Privacy and Research Ethics

- Only permitted public data will be used.
- Confidential accident investigation records will not be used.
- Source references and data provenance will be maintained.
- Missing or uncertain information will not be presented as verified facts.
- AI-generated HFACS suggestions will require human assessment.
- Private expert information and credentials will not be published.

## Development Status

- [x] Project proposal
- [x] Development environment setup
- [x] Local Git initialization
- [ ] Data source investigation
- [ ] Accident database design
- [ ] NLP and information extraction
- [ ] Machine learning development
- [ ] Model evaluation and explainability
- [ ] HFACS assessment module
- [ ] Backend development
- [ ] Frontend development
- [ ] Docker integration
- [ ] Testing and deployment
- [ ] Final documentation and demonstration

## AI Usage Disclosure

AI assistance used during development will be documented in `ai_usage.md`.

## Live Application

Not yet deployed.

## Documentation

Setup instructions, API documentation, model evaluation results, and application usage instructions will be added throughout development.
