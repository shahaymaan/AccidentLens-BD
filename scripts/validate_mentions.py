import csv
from pathlib import Path
from datetime import datetime

# Define project and data paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "raw"


# Function to load CSV files
def load_csv(filename):
    with open(DATA_DIR / filename, encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


# Load both datasets
reports = load_csv("source_reports.csv")
mentions = load_csv("accident_mentions.csv")

# Store valid source report IDs
report_ids = {report["report_id"] for report in reports}

# Store validation errors
errors = []
mention_ids = set()

valid_categories = {"Road", "Railway", "Level Crossing"}
valid_statuses = {"pending", "reviewed", "uncertain"}

# Validate each accident mention
for mention in mentions:

    mention_id = mention.get("mention_id", "")

    # Check CSV row structure
    if None in mention or None in mention.values():
        errors.append(f"{mention_id}: Incorrect number of columns.")
        continue

    # Check mention ID
    if not mention_id:
        errors.append("Missing mention ID.")
    elif mention_id in mention_ids:
        errors.append(f"{mention_id}: Duplicate mention ID.")

    mention_ids.add(mention_id)

    # Check relationship with source reports
    if mention["report_id"] not in report_ids:
        errors.append(f"{mention_id}: Invalid report ID.")

    # Check accident category
    if mention["accident_category"] not in valid_categories:
        errors.append(f"{mention_id}: Invalid accident category.")

    # Check annotation status
    if mention["annotation_status"] not in valid_statuses:
        errors.append(f"{mention_id}: Invalid annotation status.")

    # Check accident date
    if mention["accident_date"]:
        try:
            datetime.strptime(mention["accident_date"], "%Y-%m-%d")
        except ValueError:
            errors.append(f"{mention_id}: Invalid accident date.")

    # Check accident time
    if mention["accident_time"]:
        try:
            datetime.strptime(mention["accident_time"], "%H:%M")
        except ValueError:
            errors.append(f"{mention_id}: Invalid accident time.")

    # Check casualty counts
    for field in ["fatalities", "injuries"]:
        value = mention[field]

        if value != "":
            try:
                if int(value) < 0:
                    errors.append(f"{mention_id}: Negative {field}.")
            except ValueError:
                errors.append(f"{mention_id}: Invalid {field} value.")


# Count annotation statuses
reviewed = sum(
    mention.get("annotation_status") == "reviewed"
    for mention in mentions
)

pending = sum(
    mention.get("annotation_status") == "pending"
    for mention in mentions
)

uncertain = sum(
    mention.get("annotation_status") == "uncertain"
    for mention in mentions
)

pending_events = sum(
    not mention.get("event_id") for mention in mentions
)

# Display validation results
print("AccidentLens BD - Accident Mention Validation")
print("-" * 50)

print(f"Source reports: {len(reports)}")
print(f"Accident mentions: {len(mentions)}")
print(f"Reviewed annotations: {reviewed}")
print(f"Pending annotations: {pending}")
print(f"Uncertain annotations: {uncertain}")
print(f"Mentions awaiting event assignment: {pending_events}")
print(f"Validation errors: {len(errors)}")

if errors:
    for error in errors:
        print(error)
else:
    print("All accident mentions passed the structural validation.")