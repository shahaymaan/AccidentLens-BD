
import csv
from pathlib import Path

# Locate the project root directory
PROJECT_ROOT = Path(__file__).resolve().parents[1]

# Define the input file location
INPUT_FILE = PROJECT_ROOT / "data" / "raw" / "source_reports.csv"

# Read the CSV file
with open(INPUT_FILE, mode="r", encoding="utf-8-sig") as file:
    reader = csv.DictReader(file)
    reports = list(reader)

# Display the collected report metadata
print("AccidentLens BD - Source Report Inspection")
print("-" * 50)
print(f"Total reports: {len(reports)}")

for report in reports:
    print(
        f"{report['report_id']} | "
        f"{report['source']} | "
        f"{report['language']}"
    )

# Check for repeated report IDs
report_ids = [report["report_id"] for report in reports]

if len(report_ids) == len(set(report_ids)):
    print("Report IDs are unique.")
else:
    print("Warning: Duplicate report IDs detected.")

# Check for repeated source URLs
source_urls = [report["source_url"] for report in reports]

if len(source_urls) == len(set(source_urls)):
    print("Source URLs are unique.")
else:
    print("Warning: Duplicate source URLs detected.")