import hashlib
import joblib
import numpy as np
import pandas as pd
import sklearn

from scripts.linkage_preprocessing import (
    DATA_DIR,
    FEATURES,
    TARGET
)

from scripts.train_logistic import (
    build_logistic_model
)

from scripts.evaluate_linkage_models import (
    LR_THRESHOLD
)

from scripts.explain_linkage import (
    explain_prediction
)


# Model configuration
MODEL_VERSION = "1.0.0"

MODEL_DIR = DATA_DIR / "model_artifacts"

MODEL_PATH = MODEL_DIR / "linkage_model.joblib"


def main():

    training_path = (
        DATA_DIR / "train_candidates.csv"
    )

    # Load training data only
    df = pd.read_csv(training_path)

    X_train = df[FEATURES]
    y_train = df[TARGET]

    print("AccidentLens BD - Model Serialization")
    print("=" * 60)

    # Train the selected final model
    model = build_logistic_model()

    model.fit(X_train, y_train)

    original_scores = model.predict_proba(
        X_train
    )[:, 1]

    # Create training dataset fingerprint
    dataset_hash = hashlib.sha256(
        training_path.read_bytes()
    ).hexdigest()

    # Bundle model and metadata
    artifact = {
        "model_name": "Logistic Regression",
        "model_version": MODEL_VERSION,
        "pipeline": model,
        "threshold": LR_THRESHOLD,
        "features": FEATURES.copy(),
        "training_observations": len(df),
        "training_positive_pairs": int(y_train.sum()),
        "training_dataset_sha256": dataset_hash,
        "sklearn_version": sklearn.__version__,
        "candidate_date_window": 2
    }

    # Save complete fitted pipeline
    MODEL_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    joblib.dump(
        artifact,
        MODEL_PATH,
        compress=3
    )

    print("\nModel saved successfully.")
    print(f"Model path: {MODEL_PATH}")

    print(
        f"Artifact size: "
        f"{MODEL_PATH.stat().st_size:,} bytes"
    )

    # Reload our own trusted model artifact
    loaded_artifact = joblib.load(
        MODEL_PATH
    )

    loaded_model = loaded_artifact[
        "pipeline"
    ]

    loaded_scores = loaded_model.predict_proba(
        X_train
    )[:, 1]

    # Verify prediction consistency
    np.testing.assert_allclose(
        original_scores,
        loaded_scores,
        rtol=1e-12,
        atol=1e-12
    )

    original_predictions = (
        original_scores >= LR_THRESHOLD
    ).astype(int)

    loaded_predictions = (
        loaded_scores >= loaded_artifact["threshold"]
    ).astype(int)

    np.testing.assert_array_equal(
        original_predictions,
        loaded_predictions
    )

    assert loaded_artifact["features"] == FEATURES

    assert (
        loaded_artifact["threshold"]
        == LR_THRESHOLD
    )

    print("\nModel metadata")
    print("-" * 60)

    for key, value in loaded_artifact.items():

        if key != "pipeline":

            print(f"{key}: {value}")

    # Verify explainability after reloading
    example = df[df[TARGET] == 1].head(1)

    original_explanation = explain_prediction(
        model,
        example
    )

    loaded_explanation = explain_prediction(
        loaded_model,
        example
    )

    np.testing.assert_allclose(
        original_explanation["matching_score"],
        loaded_explanation["matching_score"]
    )

    np.testing.assert_allclose(
        original_explanation["contributions"]["Contribution"],
        loaded_explanation["contributions"]["Contribution"]
    )

    print("\nSerialization verification")
    print("-" * 60)

    print("Matching score consistency: PASSED")
    print("Classification consistency: PASSED")
    print("Feature schema consistency: PASSED")
    print("Threshold consistency: PASSED")
    print("Explainability consistency: PASSED")

    print("\nModel serialization completed.")


if __name__ == "__main__":
    main()