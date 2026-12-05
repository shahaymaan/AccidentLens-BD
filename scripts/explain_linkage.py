import numpy as np
import pandas as pd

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


# Explain an individual Logistic Regression prediction
def explain_prediction(model, pair):

    if len(pair) != 1:
        raise ValueError(
            "Provide exactly one accident pair."
        )

    X = pair[FEATURES]

    preprocessor = model.named_steps[
        "preprocessor"
    ]

    classifier = model.named_steps[
        "classifier"
    ]

    # Apply fitted preprocessing transformations
    transformed = preprocessor.transform(X)[0]

    feature_names = (
        preprocessor.get_feature_names_out()
    )

    coefficients = classifier.coef_[0]

    intercept = float(
        classifier.intercept_[0]
    )

    # Calculate individual log-odds contributions
    contributions = (
        transformed * coefficients
    )

    # Reconstruct the model's prediction
    reconstructed_log_odds = float(
        intercept + contributions.sum()
    )

    actual_log_odds = float(
        model.decision_function(X)[0]
    )

    matching_score = float(
        model.predict_proba(X)[0, 1]
    )

    # Verify mathematical consistency
    assert np.isclose(
        reconstructed_log_odds,
        actual_log_odds
    )

    reconstructed_score = float(
        1 / (
            1 + np.exp(-reconstructed_log_odds)
        )
    )

    assert np.isclose(
        matching_score,
        reconstructed_score
    )

    explanation = pd.DataFrame({
        "Feature": feature_names,
        "Transformed value": transformed,
        "Coefficient": coefficients,
        "Contribution": contributions
    })

    explanation["Absolute contribution"] = (
        explanation["Contribution"].abs()
    )

    explanation = explanation.sort_values(
        "Absolute contribution",
        ascending=False
    )

    return {
        "matching_score": matching_score,
        "threshold": LR_THRESHOLD,
        "prediction": int(
            matching_score >= LR_THRESHOLD
        ),
        "intercept": intercept,
        "log_odds": actual_log_odds,
        "reconstructed_score": reconstructed_score,
        "contributions": explanation
    }


def main():

    # Train using training candidates only
    df = pd.read_csv(
        DATA_DIR / "train_candidates.csv"
    )

    model = build_logistic_model()

    model.fit(
        df[FEATURES],
        df[TARGET]
    )

    print("AccidentLens BD - Explainable AI")
    print("=" * 60)

    # Select one positive and one negative example
    examples = [
        (
            "Same accident example",
            df[df[TARGET] == 1].head(1)
        ),
        (
            "Different accident example",
            df[df[TARGET] == 0].head(1)
        )
    ]

    for name, pair in examples:

        result = explain_prediction(
            model,
            pair
        )

        print(f"\n{name}")
        print("-" * 60)

        print(
            "Mention A:",
            pair["mention_id_a"].iloc[0]
        )

        print(
            "Mention B:",
            pair["mention_id_b"].iloc[0]
        )

        print(
            "Actual class:",
            int(pair[TARGET].iloc[0])
        )

        print(
            "Predicted class:",
            result["prediction"]
        )

        print(
            f"Matching score: "
            f"{result['matching_score']:.6f}"
        )

        print(
            f"Classification threshold: "
            f"{result['threshold']:.2f}"
        )

        print(
            f"Intercept: "
            f"{result['intercept']:.6f}"
        )

        print(
            f"Log-odds: "
            f"{result['log_odds']:.6f}"
        )

        print(
            f"Reconstructed score: "
            f"{result['reconstructed_score']:.6f}"
        )

        print("\nIndividual feature contributions")

        print(
            result["contributions"]
            .round(4)
            .to_string(index=False)
        )

        print(
            "\nExplanation consistency check: PASSED"
        )

    print("\nExplainable AI assessment completed.")


if __name__ == "__main__":
    main()