import csv
from pathlib import Path
from datetime import datetime
from itertools import combinations
from difflib import SequenceMatcher

# Define file paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "raw"

INPUT_FILE = DATA_DIR / "accident_mentions.csv"
OUTPUT_FILE = DATA_DIR / "pilot_pairs.csv"




# Calculate accident date difference
def date_difference(a, b):
    if not a or not b:
        return None

    date_a = datetime.strptime(a, "%Y-%m-%d")
    date_b = datetime.strptime(b, "%Y-%m-%d")

    return abs((date_a - date_b).days)


# Calculate time difference using accident date and time
def time_difference(a, b):
    if not all([
        a["accident_date"], a["accident_time"],
        b["accident_date"], b["accident_time"]
    ]):
        return None

    time_a = datetime.strptime(
        a["accident_date"] + " " + a["accident_time"],
        "%Y-%m-%d %H:%M"
    )

    time_b = datetime.strptime(
        b["accident_date"] + " " + b["accident_time"],
        "%Y-%m-%d %H:%M"
    )

    return abs((time_a - time_b).total_seconds()) / 60


# Check categorical agreement
def category_match(a, b):
    if not a.strip() or not b.strip():
        return None

    return int(a.strip().casefold() == b.strip().casefold())

# Compare upazilas within their respective districts
def upazila_match(a, b):

    districts = category_match(
        a["district"], b["district"]
    )

    upazilas = category_match(
        a["upazila"], b["upazila"]
    )

    if districts is None or upazilas is None:
        return None

    return int(districts == 1 and upazilas == 1)



# Calculate location string similarity
def text_similarity(a, b):
    a = a.strip().casefold()
    b = b.strip().casefold()

    if not a or not b:
        return None

    score_ab = SequenceMatcher(None, a, b).ratio()
    score_ba = SequenceMatcher(None, b, a).ratio()

    return round((score_ab + score_ba) / 2, 4)


# Calculate vehicle similarity using Jaccard similarity
def vehicle_similarity(a, b):
    set_a = {v.strip().casefold() for v in a.split(";") if v.strip()}
    set_b = {v.strip().casefold() for v in b.split(";") if v.strip()}

    if not set_a or not set_b:
        return None

    intersection = set_a.intersection(set_b)
    union = set_a.union(set_b)

    return round(len(intersection) / len(union), 4)


# Calculate casualty count difference
def numeric_difference(a, b):
    if a == "" or b == "":
        return None

    return abs(int(a) - int(b))



# Generate comparison features for two accident mentions
def build_pair_features(a, b):

    return {
        "date_difference_days": date_difference(
            a["accident_date"], b["accident_date"]
        ),
        "time_difference_minutes": time_difference(a, b),
        "district_match": category_match(
            a["district"], b["district"]
        ),
        "upazila_match": upazila_match(a, b),
        "category_match": category_match(
            a["accident_category"], b["accident_category"]
        ),
        "location_similarity": text_similarity(
            a["location"], b["location"]
        ),
        "vehicle_similarity": vehicle_similarity(
            a["vehicle_types"], b["vehicle_types"]
        ),
        "fatality_difference": numeric_difference(
            a["fatalities"], b["fatalities"]
        ),
        "injury_difference": numeric_difference(
            a["injuries"], b["injuries"]
        )
    }


# Generate labelled pairs for ML development
def main(input_file=INPUT_FILE, output_file=OUTPUT_FILE):

    # Load accident mentions
    with open(
        input_file,
        encoding="utf-8-sig",
        newline=""
    ) as file:

        mentions = list(csv.DictReader(file))

    # Select reviewed mentions with assigned event IDs
    eligible_mentions = [
        mention for mention in mentions
        if mention["annotation_status"] == "reviewed"
        and mention["event_id"].strip()
    ]

    pairs = []

    for a, b in combinations(eligible_mentions, 2):

        # Exclude mentions from the same article
        if a["report_id"] == b["report_id"]:
            continue

        pair = {
            "mention_id_a": a["mention_id"],
            "mention_id_b": b["mention_id"],
            **build_pair_features(a, b),
            "same_accident": int(
                a["event_id"] == b["event_id"]
            )
        }

        pairs.append(pair)

    # Display results
    print("AccidentLens BD - Pilot Pair Generation")
    print("-" * 50)

    print(f"Total mentions: {len(mentions)}")
    print(f"Eligible mentions: {len(eligible_mentions)}")
    print(f"Excluded mentions: {len(mentions) - len(eligible_mentions)}")
    print(f"Generated pairs: {len(pairs)}")

    positive_pairs = sum(
        pair["same_accident"] == 1
        for pair in pairs
    )

    negative_pairs = sum(
        pair["same_accident"] == 0
        for pair in pairs
    )

    print(f"Positive pairs: {positive_pairs}")
    print(f"Negative pairs: {negative_pairs}")

    # Display individual pair features
    for pair in pairs:

        print("\nPair details:")

        for key, value in pair.items():
            print(f"{key}: {value}")

    # Export generated pairs
    if pairs:

        with open(
            output_file,
            "w",
            encoding="utf-8-sig",
            newline=""
        ) as file:

            writer = csv.DictWriter(
                file,
                fieldnames=list(pairs[0].keys())
            )

            writer.writeheader()
            writer.writerows(pairs)

        print(f"\nPilot pairs saved to: {output_file}")

    else:

        print("\nNo eligible pairs available.")


if __name__ == "__main__":
    main()
