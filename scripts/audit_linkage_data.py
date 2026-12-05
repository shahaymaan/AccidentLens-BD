import csv
from collections import Counter
from pathlib import Path

# Define project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "raw"


# Load CSV datasets
def load_csv(filename):

    with open(
        DATA_DIR / filename,
        encoding="utf-8-sig",
        newline=""
    ) as file:

        return list(csv.DictReader(file))


mentions = load_csv("accident_mentions.csv")
pairs = load_csv("pilot_pairs.csv")

# Select eligible reference annotations
eligible_mentions = [
    mention for mention in mentions
    if mention["annotation_status"] == "reviewed"
    and mention["event_id"].strip()
]

# Count reports per unique event
event_counts = Counter(
    mention["event_id"]
    for mention in eligible_mentions
)

# Separate positive and negative pairs
positive_pairs = [
    pair for pair in pairs
    if pair["same_accident"] == "1"
]

negative_pairs = [
    pair for pair in pairs
    if pair["same_accident"] == "0"
]

# Display general dataset statistics
print("AccidentLens BD - ML Dataset Quality Assessment")
print("-" * 50)

print(f"Reviewed mentions: {len(eligible_mentions)}")
print(f"Unique accident events: {len(event_counts)}")
print(f"Total pairs: {len(pairs)}")
print(f"Positive pairs: {len(positive_pairs)}")
print(f"Negative pairs: {len(negative_pairs)}")

if pairs:
    majority_accuracy = max(
        len(positive_pairs),
        len(negative_pairs)
    ) / len(pairs)

    print(
        f"Majority-class baseline accuracy: "
        f"{majority_accuracy:.2%}"
    )

# Inspect reports per accident event
print("\nReviewed mentions per event")
print("-" * 50)

for event_id, count in sorted(event_counts.items()):
    print(f"{event_id}: {count}")

# Identify events with only one reviewed report
single_report_events = [
    event_id
    for event_id, count in event_counts.items()
    if count == 1
]

print(
    f"\nSingle-report events: "
    f"{len(single_report_events)}"
)

print(
    "Event IDs:",
    ", ".join(single_report_events) or "None"
)

# Assess missing feature values

feature_names = [
    "date_difference_days",
    "time_difference_minutes",
    "district_match",
    "upazila_match",
    "category_match",
    "location_similarity",
    "vehicle_similarity",
    "fatality_difference",
    "injury_difference"
]


print("\nMissing feature values")
print("-" * 50)

for feature in feature_names:

    missing = sum(
        not pair.get(feature, "").strip()
        for pair in pairs
    )

    percentage = (
        missing / len(pairs) * 100
        if pairs else 0
    )

    print(
        f"{feature}: "
        f"{missing} ({percentage:.2f}%)"
    )


# Evaluate alternative date-based candidate windows
print("\nCandidate filtering assessment")
print("-" * 50)

for window in [0, 1, 2, 3, 7]:

    candidates = [
        pair for pair in pairs
        if not pair["date_difference_days"].strip()
        or float(pair["date_difference_days"]) <= window
    ]

    retained_positive = sum(
        pair["same_accident"] == "1"
        for pair in candidates
    )

    retained_negative = sum(
        pair["same_accident"] == "0"
        for pair in candidates
    )

    recall = (
        retained_positive / len(positive_pairs)
        if positive_pairs else 0
    )

    print(f"\nDate window: {window} day(s)")
    print(f"Retained pairs: {len(candidates)}")
    print(f"Retained positives: {retained_positive}")
    print(f"Retained negatives: {retained_negative}")
    print(f"Positive pair retention: {recall:.2%}")


# Identify potentially challenging negative pairs
hard_negatives = [
    pair for pair in negative_pairs
    if pair["date_difference_days"].strip()
    and float(pair["date_difference_days"]) <= 2
    and pair["district_match"] == "1"
    and pair["category_match"] == "1"
]

print("\nPotential hard-negative pairs")
print("-" * 50)

print(f"Total: {len(hard_negatives)}")

for pair in hard_negatives:

    print(
        f'{pair["mention_id_a"]} - '
        f'{pair["mention_id_b"]} | '
        f'Date difference: '
        f'{pair["date_difference_days"]} day(s) | '
        f'Vehicle similarity: '
        f'{pair["vehicle_similarity"]}'
    )