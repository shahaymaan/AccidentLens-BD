import os
import joblib
import pandas as pd
import sklearn

from pathlib import Path
from functools import lru_cache

from backend.schemas import (
    LinkageRequest,
    LinkageResponse,
    FeatureContribution
)

from scripts.linkage_preprocessing import FEATURES

from scripts.explain_linkage import explain_prediction

from scripts.evaluate_linkage_models import LR_THRESHOLD


# Model artifact location
PROJECT_ROOT = Path(__file__).resolve().parents[1]

MODEL_PATH = Path(
    os.getenv(
        "ACCIDENTLENS_MODEL_PATH",
        str(
            PROJECT_ROOT
            / "data"
            / "raw"
            / "model_artifacts"
            / "linkage_model.joblib"
        )
    )
)


# Load and cache the trusted trained model
@lru_cache(maxsize=1)
def load_linkage_model():

    if not MODEL_PATH.is_file():

        raise FileNotFoundError(
            "Trained linkage model is unavailable."
        )

    artifact = joblib.load(MODEL_PATH)

    # Verify compatibility
    if artifact["sklearn_version"] != sklearn.__version__:

        raise RuntimeError(
            "Scikit-learn version mismatch."
        )

    if artifact["features"] != FEATURES:

        raise RuntimeError(
            "Model feature schema mismatch."
        )

    if artifact["threshold"] != LR_THRESHOLD:

        raise RuntimeError(
            "Model threshold mismatch."
        )

    if artifact["pipeline"].classes_.tolist() != [0, 1]:

        raise RuntimeError(
            "Unexpected model target classes."
        )

    return artifact


# Generate a prediction and individual explanation
def predict_linkage(request: LinkageRequest):

    values = request.model_dump()

    # Require features that were complete during training
    required_features = [
        "date_difference_days",
        "district_match",
        "category_match",
        "location_similarity",
        "vehicle_similarity"
    ]

    missing_features = [
        feature
        for feature in required_features
        if values[feature] is None
    ]

    if missing_features:

        raise ValueError(
            "Insufficient comparison information: "
            + ", ".join(missing_features)
        )

    artifact = load_linkage_model()

    # Enforce the evaluated candidate date window
    if (
        values["date_difference_days"]
        > artifact["candidate_date_window"]
    ):

        raise ValueError(
            "Pair is outside the candidate date window."
        )

    # Prepare model input
    pair = pd.DataFrame(
        [values],
        columns=FEATURES,
        dtype=float
    )

    # Reuse our existing explainability function
    result = explain_prediction(
        artifact["pipeline"],
        pair
    )

    contributions = []

    for _, row in result["contributions"].iterrows():

        contributions.append(
            FeatureContribution(
                feature=str(row["Feature"]),
                transformed_value=float(
                    row["Transformed value"]
                ),
                coefficient=float(row["Coefficient"]),
                contribution=float(row["Contribution"])
            )
        )

    if result["prediction"] == 1:

        recommendation = "Suggested match"

    else:

        recommendation = "Match not established"

    return LinkageResponse(
        model_version=artifact["model_version"],
        matching_score=result["matching_score"],
        threshold=result["threshold"],
        prediction=result["prediction"],
        recommendation=recommendation,
        intercept=result["intercept"],
        log_odds=result["log_odds"],
        contributions=contributions,
        requires_human_review=True
    )


# Verify inference without accessing training data
def main():

    artifact = load_linkage_model()

    print("AccidentLens BD - Model Service")
    print("=" * 60)

    print(f"Model: {artifact['model_name']}")
    print(f"Version: {artifact['model_version']}")
    print(f"Threshold: {artifact['threshold']}")

    print("\nModel compatibility: PASSED")

    # Synthetic comparison features for testing
    request = LinkageRequest(
        date_difference_days=0,
        time_difference_minutes=10,
        district_match=1,
        upazila_match=1,
        category_match=1,
        location_similarity=0.90,
        vehicle_similarity=1.0,
        fatality_difference=0,
        injury_difference=None
    )

    response = predict_linkage(request)

    print("\nSynthetic inference result")
    print("-" * 60)

    print(
        response.model_dump_json(indent=2)
    )

    # Verify that repeated loading uses the cached model
    assert load_linkage_model() is artifact

    print("\nModel caching: PASSED")
    print("Model service verification completed.")


if __name__ == "__main__":
    main()