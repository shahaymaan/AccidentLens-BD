import csv
import json
from pathlib import Path

# Define project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "raw"
ARTICLES_DIR = DATA_DIR / "articles"

INPUT_FILE = DATA_DIR / "source_reports.csv"
OUTPUT_FILE = DATA_DIR / "ingested_reports.jsonl"

# Load registered source reports
with open(INPUT_FILE, encoding="utf-8-sig", newline="") as file:
    reports = list(csv.DictReader(file))

# Store ingestion results
ingested_reports = []
missing_reports = []
empty_reports = []

# Read available article text files
for report in reports:

    report_id = report["report_id"]

    article_path = ARTICLES_DIR / f"{report_id}.txt"

    # Check whether the article exists
    if not article_path.exists():
        missing_reports.append(report_id)
        continue

    # Read Bengali or English article text
    article_text = article_path.read_text(
        encoding="utf-8-sig"
    ).strip()

    # Exclude empty files
    if not article_text:
        empty_reports.append(report_id)
        continue

    # Combine article text with source metadata
    record = {
        "report_id": report_id,
        "source": report["source"],
        "language": report["language"],
        "source_url": report["source_url"],
        "article_text": article_text
    }

    ingested_reports.append(record)

# Export ingested articles in JSONL format
with open(OUTPUT_FILE, "w", encoding="utf-8") as file:

    for record in ingested_reports:

        file.write(
            json.dumps(record, ensure_ascii=False) + "\n"
        )

# Display ingestion summary
print("AccidentLens BD - Article Text Ingestion")
print("-" * 50)

print(f"Registered reports: {len(reports)}")
print(f"Ingested reports: {len(ingested_reports)}")
print(f"Missing article files: {len(missing_reports)}")
print(f"Empty article files: {len(empty_reports)}")

print("\nIngested article details:")

for record in ingested_reports:

    print(
        f'{record["report_id"]} | '
        f'{record["source"]} | '
        f'{record["language"]} | '
        f'{len(record["article_text"])} characters'
    )

print(f"\nOutput saved to: {OUTPUT_FILE}")