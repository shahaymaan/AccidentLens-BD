import csv
from pathlib import Path
from collections import Counter


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "raw"

DATE_WINDOW = 2

# Fixed event-level testing partition
TEST_EVENTS = {
    "A006",
    "A013",
    "A014",
    "A017",
    "A018",
    "A024",
    "A028",
    "A029"
}


# Load CSV files
def load_csv(filename):

    with open(
        DATA_DIR / filename,
        encoding="utf-8-sig",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        return list(reader), reader.fieldnames


# Save CSV files
def save_csv(filename, rows, fieldnames):

    with open(
        DATA_DIR / filename,
        "w",
        encoding="utf-8",
        newline=""
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames
        )

        writer.writeheader()
        writer.writerows(rows)


# Candidate filtering rule
def is_candidate(pair):

    date_difference = pair["date_difference_days"]

    # Retain records with unknown dates for review
    if not date_difference.strip():
        return True

    return float(date_difference) <= DATE_WINDOW


def main():

    mentions, _ = load_csv("accident_mentions.csv")

    pairs, pair_fields = load_csv("pilot_pairs.csv")

    # Include only reviewed and assigned mentions
    eligible_mentions = [
        mention for mention in mentions
        if mention["annotation_status"] == "reviewed"
        and mention["event_id"].strip()
    ]

    # Map mention IDs to their reference event IDs
    mention_to_event = {
        mention["mention_id"]: mention["event_id"]
        for mention in eligible_mentions
    }

    all_events = set(mention_to_event.values())

    if not TEST_EVENTS.issubset(all_events):
        raise ValueError(
            "One or more testing events are missing."
        )

    train_events = all_events - TEST_EVENTS

    # Check event-level separation
    assert train_events.isdisjoint(TEST_EVENTS)

    train_mentions = {
        mention_id
        for mention_id, event_id
        in mention_to_event.items()
        if event_id in train_events
    }

    test_mentions = {
        mention_id
        for mention_id, event_id
        in mention_to_event.items()
        if event_id in TEST_EVENTS
    }

    assert train_mentions.isdisjoint(test_mentions)

    # Assign pairs using their underlying event groups
    train_pairs = []
    test_pairs = []
    excluded_pairs = []

    for pair in pairs:

        a = pair["mention_id_a"]
        b = pair["mention_id_b"]

        # Verify the reference target
        expected_label = int(
            mention_to_event[a] == mention_to_event[b]
        )

        if int(pair["same_accident"]) != expected_label:
            raise ValueError(
                f"Inconsistent target label: {a}, {b}"
            )

        if a in train_mentions and b in train_mentions:

            train_pairs.append(pair)

        elif a in test_mentions and b in test_mentions:

            test_pairs.append(pair)

        else:

            excluded_pairs.append(pair)

    # Apply identical filtering to both partitions
    train_candidates = [
        pair for pair in train_pairs
        if is_candidate(pair)
    ]

    test_candidates = [
        pair for pair in test_pairs
        if is_candidate(pair)
    ]

    # Ensure both classes exist in each candidate set
    for dataset in [train_candidates, test_candidates]:

        labels = {
            pair["same_accident"]
            for pair in dataset
        }

        if labels != {"0", "1"}:

            raise ValueError(
                "A candidate partition lacks one class."
            )

    # Save complete partitions
    save_csv(
        "train_pairs.csv",
        train_pairs,
        pair_fields
    )

    save_csv(
        "test_pairs.csv",
        test_pairs,
        pair_fields
    )

    # Save filtered ML datasets
    save_csv(
        "train_candidates.csv",
        train_candidates,
        pair_fields
    )

    save_csv(
        "test_candidates.csv",
        test_candidates,
        pair_fields
    )

    # Save event-level split information
    split_records = [
        {
            "event_id": event_id,
            "split": (
                "test"
                if event_id in TEST_EVENTS
                else "train"
            )
        }
        for event_id in sorted(all_events)
    ]

    save_csv(
        "event_split.csv",
        split_records,
        ["event_id", "split"]
    )

    # Display summary
    print("AccidentLens BD - Event-Level Dataset Split")
    print("-" * 50)

    print(f"Total unique events: {len(all_events)}")
    print(f"Training events: {len(train_events)}")
    print(f"Testing events: {len(TEST_EVENTS)}")

    print(f"\nTraining mentions: {len(train_mentions)}")
    print(f"Testing mentions: {len(test_mentions)}")

    print(
        f"Overlapping events: "
        f"{len(train_events & TEST_EVENTS)}"
    )

    print(
        f"Overlapping mentions: "
        f"{len(train_mentions & test_mentions)}"
    )

    print(f"\nTraining pairs: {len(train_pairs)}")
    print(f"Testing pairs: {len(test_pairs)}")

    print(
        f"Excluded cross-partition pairs: "
        f"{len(excluded_pairs)}"
    )

    print(
        f"Excluded cross-partition candidates: "
        f"{sum(is_candidate(p) for p in excluded_pairs)}"
    )

    print(f"\nCandidate date window: {DATE_WINDOW} days")

    for name, dataset in [
        ("Training", train_candidates),
        ("Testing", test_candidates)
    ]:

        counts = Counter(
            pair["same_accident"]
            for pair in dataset
        )

        print(f"\n{name} candidate dataset")
        print("-" * 50)

        print(f"Total candidates: {len(dataset)}")
        print(f"Positive pairs: {counts['1']}")
        print(f"Negative pairs: {counts['0']}")

    print("\nDataset splitting completed successfully.")


if __name__ == "__main__":
    main()