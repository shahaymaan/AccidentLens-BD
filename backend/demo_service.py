"""Bounded, read-only public examples. No external API or database access."""
from functools import lru_cache
import json
from pathlib import Path
from typing import Literal

from fastapi import APIRouter, HTTPException
from backend.schemas import ComparisonRequest
from backend.feature_service import generate_linkage_features
from backend.model_service import predict_linkage

router = APIRouter(tags=["Public demo"])
CaseName = Literal["same", "different", "missing"]


def mention(**updates):
    record = {
        "accident_date": "2026-12-01", "accident_time": "09:15",
        "division": None, "district": "Bogura", "upazila": None,
        "location": "Sample highway junction", "accident_category": "Road",
        "accident_type": "Collision", "vehicle_types": ["Bus", "Truck"],
        "fatalities": None, "fatality_qualifier": None,
        "injuries": 2, "injury_qualifier": "reported",
        "reported_factors": ["Wet road surface"],
        "evidence_notes": "Fictional example. Cause not established."
    }
    record.update(updates)
    return record


def sample_case(case):
    a = mention()
    text_a = ("On 1 December 2026 at 09:15, a bus and truck collided at "
              "Sample highway junction in Bogura. Two people were injured. "
              "The road was reportedly wet. Fatalities were not reported.")
    if case == "same":
        b = mention(accident_time="09:20", vehicle_types=["Truck", "Bus"],
                    injuries=None, injury_qualifier=None, reported_factors=[])
        text_b = ("A truck and bus collided at Sample highway junction in "
                  "Bogura on 1 December 2026 at about 09:20. Casualty "
                  "counts were not provided.")
        expected = "Same fictional accident"
    elif case == "different":
        b = mention(accident_time="16:00", district="Sylhet",
                    location="Sample railway station", accident_category="Railway",
                    accident_type="Derailment", vehicle_types=["Passenger train"],
                    fatalities=0, fatality_qualifier="reported", injuries=0,
                    injury_qualifier="reported", reported_factors=[])
        text_b = ("On 1 December 2026 at 16:00, a passenger train derailed "
                  "at Sample railway station in Sylhet. No casualties were reported "
                  "and the report explicitly stated zero fatalities and injuries.")
        expected = "Different fictional accidents"
    else:
        a = mention(accident_category="Level Crossing", location="Sample level crossing",
                    vehicle_types=["Passenger train", "Car"], injuries=None,
                    injury_qualifier=None, reported_factors=[])
        b = mention(accident_date=None, accident_time=None, district="Bogura",
                    location=None, accident_category="Level Crossing",
                    vehicle_types=["Passenger train", "Car"], injuries=None,
                    injury_qualifier=None, reported_factors=[])
        text_a = ("On 1 December 2026 at 09:15, a passenger train and car "
                  "collided at Sample level crossing in Bogura. Casualty counts "
                  "were not reported.")
        text_b = ("A passenger train and car collided at a level crossing "
                  "in Bogura. The date, specific location and casualty counts "
                  "were not provided.")
        expected = "Insufficient information for reliable comparison"
    return a, b, text_a, text_b, expected


@lru_cache(maxsize=3)
def build_demo_case(case):
    a, b, text_a, text_b, expected = sample_case(case)
    pair = ComparisonRequest(mention_a=a, mention_b=b)
    features = generate_linkage_features(pair.mention_a, pair.mention_b)
    result = None
    rejection = None
    try:
        result = predict_linkage(features).model_dump(mode="json")
    except ValueError as error:
        if case != "missing":
            raise
        rejection = str(error)
    taxonomy = json.loads(Path(__file__).with_name("hfacs_taxonomy.json").read_text(encoding="utf-8"))
    return {
        "case": case, "data_origin": "synthetic",
        "expected": expected, "reports": [
            {"id": "DEMO-A", "text": text_a, "accident": pair.mention_a.model_dump(mode="json")},
            {"id": "DEMO-B", "text": text_b, "accident": pair.mention_b.model_dump(mode="json")}
        ],
        "features": features.model_dump(mode="json"),
        "linkage": result, "comparison_rejected": rejection,
        "taxonomy_version": taxonomy["version"],
        "taxonomy": [{k: item[k] for k in ("id", "level", "name", "evidence_required")}
                     for item in taxonomy["categories"]]
    }


@router.get("/demo/case", summary="Read a fixed synthetic example and its trained-model comparison")
def public_demo_case(case: CaseName = "same"):
    try:
        return build_demo_case(case)
    except Exception:
        raise HTTPException(status_code=503, detail="Public demo is temporarily unavailable.") from None
