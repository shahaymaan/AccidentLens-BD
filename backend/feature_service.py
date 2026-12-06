
from datetime import datetime

from scripts.extract_llm import AccidentMention
from scripts.generate_pairs import build_pair_features

from backend.schemas import LinkageRequest


# Convert nullable values to CSV-compatible strings
def to_csv_value(value):

    if value is None:
        return ""

    return str(value).strip()


# Validate standardized dates and times
def validate_temporal_value(value, date_format):

    if not value:
        return

    parsed = datetime.strptime(value, date_format)

    if parsed.strftime(date_format) != value:

        raise ValueError(
            "Invalid date or time format."
        )


# Adapt structured extraction output
def adapt_mention(mention: AccidentMention):

    values = mention.model_dump()

    adapted = {
        field: to_csv_value(values[field])
        for field in [
            "accident_date",
            "accident_time",
            "district",
            "upazila",
            "location",
            "accident_category",
            "fatalities",
            "injuries"
        ]
    }

    # Convert vehicle lists to semicolon-separated text
    adapted["vehicle_types"] = ";".join(
        vehicle.strip()
        for vehicle in values["vehicle_types"]
        if vehicle.strip()
    )

    validate_temporal_value(
        adapted["accident_date"],
        "%Y-%m-%d"
    )

    validate_temporal_value(
        adapted["accident_time"],
        "%H:%M"
    )

    return adapted


# Generate validated ML comparison features
def generate_linkage_features(
    mention_a: AccidentMention,
    mention_b: AccidentMention
):

    adapted_a = adapt_mention(mention_a)

    adapted_b = adapt_mention(mention_b)

    features = build_pair_features(
        adapted_a,
        adapted_b
    )

    return LinkageRequest.model_validate(features)


# Functional verification using synthetic mentions
def main():

    mention_a = AccidentMention(
        accident_date="2026-11-15",
        accident_time="09:00",
        division=None,
        district="Gazipur",
        upazila=None,
        location="Gazipur Chowrasta",
        accident_category="Road",
        accident_type="Collision",
        vehicle_types=["Bus", "Motorcycle"],
        fatalities=0,
        fatality_qualifier="reported",
        injuries=None,
        injury_qualifier=None,
        reported_factors=[],
        evidence_notes="Synthetic test report A"
    )

    mention_b = mention_a.model_copy(
        update={
            "accident_time": "09:10",
            "vehicle_types": ["Motorcycle", "Bus"],
            "injuries": 3,
            "injury_qualifier": "minimum",
            "evidence_notes": "Synthetic test report B"
        }
    )

    print("AccidentLens BD - Feature Service")
    print("=" * 60)

    features = generate_linkage_features(
        mention_a,
        mention_b
    )

    print("\nGenerated comparison features")
    print("-" * 60)

    print(features.model_dump_json(indent=2))

    # Verify expected feature values
    assert features.date_difference_days == 0
    assert features.time_difference_minutes == 10
    assert features.district_match == 1
    assert features.upazila_match is None
    assert features.category_match == 1
    assert features.location_similarity == 1.0
    assert features.vehicle_similarity == 1.0
    assert features.fatality_difference == 0
    assert features.injury_difference is None

    print("\nFeature calculation: PASSED")

    # Check that zero is not treated as missing
    assert adapt_mention(mention_a)["fatalities"] == "0"
    assert adapt_mention(mention_a)["injuries"] == ""

    print("Zero and missing-value preservation: PASSED")

    # Verify symmetry
    reversed_features = generate_linkage_features(
        mention_b,
        mention_a
    )

    assert (
        features.model_dump()
        == reversed_features.model_dump()
    )

    print("Feature symmetry: PASSED")

    # Verify missing location handling
    missing_location = mention_b.model_copy(
        update={"location": None}
    )

    missing_features = generate_linkage_features(
        mention_a,
        missing_location
    )

    assert missing_features.location_similarity is None

    print("Missing location handling: PASSED")

    print("\nFeature service verification completed.")


if __name__ == "__main__":
    main()