import os
import json

from uuid import uuid4
from urllib.request import Request, urlopen
from urllib.error import HTTPError


BASE_URL = "http://127.0.0.1:8000"


def call_api(path, expected_status, payload=None,
             authenticated=True):

    headers = {
        "Content-Type": "application/json"
    }

    if authenticated:
        headers["X-API-Key"] = os.environ[
            "ACCIDENTLENS_API_KEY"
        ]

    data = (
        json.dumps(payload).encode("utf-8")
        if payload is not None
        else None
    )

    request = Request(
        BASE_URL + path,
        data=data,
        headers=headers,
        method="POST" if payload is not None else "GET"
    )

    try:

        with urlopen(request, timeout=30) as response:

            status = response.status
            body = json.loads(response.read())

    except HTTPError as error:

        status = error.code
        body = json.loads(error.read())

    assert status == expected_status, (
        f"{path}: Expected HTTP {expected_status}, "
        f"received HTTP {status}"
    )

    return body


def main():

    # Prevent accidental testing against research data
    if os.getenv("ACCIDENTLENS_DB_PATH") != \
            "/tmp/security_test.db":

        raise RuntimeError(
            "Run this test only with the isolated test database."
        )

    test_id = uuid4().hex

    accident_a = {
        "accident_date": "2026-11-15",
        "accident_time": "09:00",
        "division": None,
        "district": "Gazipur",
        "upazila": None,
        "location": "Gazipur Chowrasta",
        "accident_category": "Road",
        "accident_type": "Collision",
        "vehicle_types": ["Bus", "Motorcycle"],
        "fatalities": 0,
        "fatality_qualifier": "reported",
        "injuries": 3,
        "injury_qualifier": "minimum",
        "reported_factors": [],
        "evidence_notes": "Synthetic smoke test"
    }

    accident_b = {
        **accident_a,
        "accident_time": "09:10",
        "injury_qualifier": "reported"
    }

    report_a = {
        "source": "Synthetic Source A",
        "language": "bn",
        "source_url": (
            f"https://example.com/test-{test_id}-a"
        ),
        "publication_date": "2026-11-15",
        "accident": accident_a
    }

    report_b = {
        **report_a,
        "source": "Synthetic Source B",
        "language": "en",
        "source_url": (
            f"https://example.com/test-{test_id}-b"
        ),
        "accident": accident_b
    }

    # Test 1: Backend health
    health = call_api(
        "/health", 200, authenticated=False
    )

    assert health["status"] == "healthy"

    print("T1: Backend health - PASSED")

    # Test 2: Unauthorized database modification
    call_api(
        "/reports/register",
        401,
        report_a,
        authenticated=False
    )

    print("T2: Unauthorized registration blocked - PASSED")

    # Test 3: Register first report
    first = call_api(
        "/reports/register", 201, report_a
    )

    assert first["annotation_status"] == "pending"

    print("T3: Report registration - PASSED")

    # Test 4: Duplicate protection
    call_api(
        "/reports/register", 409, report_a
    )

    print("T4: Duplicate report protection - PASSED")

    # Test 5: Register second report
    second = call_api(
        "/reports/register", 201, report_b
    )

    assert first["mention_id"] != second["mention_id"]

    print("T5: Second report registration - PASSED")

    # Test 6: ML comparison and explainability
    comparison = call_api(
        "/linkage/compare",
        200,
        {
            "mention_a": accident_a,
            "mention_b": accident_b
        }
    )

    linkage = comparison["linkage"]

    assert 0 <= linkage["matching_score"] <= 1
    assert linkage["requires_human_review"] is True
    assert len(linkage["contributions"]) > 0

    print("T6: ML inference and XAI - PASSED")

    print(
        f"    Matching score: "
        f"{linkage['matching_score']:.6f}"
    )

    # Prepare consolidated event characteristics
    event_details = {
        key: value
        for key, value in accident_a.items()
        if key not in [
            "reported_factors",
            "evidence_notes"
        ]
    }

    creation_payload = {
        "mention_ids": [first["mention_id"]],
        "accident": event_details,
        "conflict_notes": "Synthetic smoke test.",
        "confirmed": True
    }

    # Test 7: Human-approved event creation
    event = call_api(
        "/events/create",
        201,
        creation_payload
    )

    assert event["verification_status"] == "reviewed"

    print("T7: Event creation - PASSED")

    # Test 8: Prevent duplicate event assignment
    call_api(
        "/events/create",
        409,
        creation_payload
    )

    print("T8: Duplicate assignment protection - PASSED")

    linking_payload = {
        "event_id": event["event_id"],
        "mention_ids": [second["mention_id"]],
        "review_notes": "Confirmed synthetic match.",
        "confirmed": True
    }

    # Test 9: Link second report
    call_api(
        "/events/link",
        200,
        linking_payload
    )

    print("T9: Additional report linking - PASSED")

    # Test 10: Prevent repeated linking
    call_api(
        "/events/link",
        409,
        linking_payload
    )

    print("T10: Repeated linking blocked - PASSED")

    # Test 11: Verify consolidated database
    events = call_api(
        "/events?limit=500", 200
    )

    saved_event = next(
        item for item in events
        if item["event_id"] == event["event_id"]
    )

    assert saved_event["supporting_report_count"] == 2
    assert saved_event["linked_mention_count"] == 2

    assert saved_event["accident"]["fatalities"] == 0
    assert saved_event["accident"]["injuries"] == 3

    assert (
        saved_event["accident"]["injury_qualifier"]
        == "minimum"
    )

    print("T11: Consolidation and casualty integrity - PASSED")

    # Test 12: Verify original source information
    reports = call_api(
        "/reports?limit=500", 200
    )

    linked_reports = [
        item for item in reports
        if item["event_id"] == event["event_id"]
    ]

    assert len(linked_reports) == 2

    assert all(
        item["annotation_status"] == "reviewed"
        for item in linked_reports
    )

    qualifiers = {
        item["accident"]["injury_qualifier"]
        for item in linked_reports
    }

    assert qualifiers == {"reported", "minimum"}

    print("T12: Original source traceability - PASSED")

    print("\n" + "=" * 60)
    print("ALL 12 BACKEND INTEGRATION TESTS PASSED")
    print("=" * 60)


if __name__ == "__main__":

    main()