import pandas as pd

from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from sklearn.metrics import (
    average_precision_score,
    roc_auc_score
)

from scripts.linkage_preprocessing import (
    DATA_DIR,
    FEATURES,
    TARGET,
    build_preprocessor
)

from scripts.linkage_baseline import (
    evaluate_predictions,
    print_metrics
)


# Construct reusable Logistic Regression pipeline
def build_logistic_model(C=1.0):

    return Pipeline([
        (
            "preprocessor",
            build_preprocessor(scale=True)
        ),
        (
            "classifier",
            LogisticRegression(
                C=C,
                solver="lbfgs",
                class_weight="balanced",
                max_iter=2000
            )
        )
    ])


def main():

    # Load training data only
    df = pd.read_csv(
        DATA_DIR / "train_candidates.csv"
    )

    X_train = df[FEATURES]
    y_train = df[TARGET]

    print("AccidentLens BD - Logistic Regression")
    print("-" * 60)

    print(f"Training observations: {len(X_train)}")
    print(f"Original features: {len(FEATURES)}")

    # Construct and train the pipeline
    model = build_logistic_model()

    model.fit(X_train, y_train)

    print("\nModel training completed.")

    # Generate training predictions
    predictions = model.predict(X_train)

    probabilities = model.predict_proba(
        X_train
    )[:, 1]

    # Calculate classification metrics
    metrics = evaluate_predictions(
        y_train,
        predictions
    )

    metrics["ROC-AUC"] = roc_auc_score(
        y_train,
        probabilities
    )

    metrics["Average precision"] = (
        average_precision_score(
            y_train,
            probabilities
        )
    )

    print_metrics(
        "Logistic Regression - Training performance",
        metrics
    )

    # Inspect model convergence
    classifier = model.named_steps["classifier"]

    print("\nModel information")
    print("-" * 60)

    print(f"Regularization C: {classifier.C}")
    print(f"Solver: {classifier.solver}")
    print(f"Class weight: {classifier.class_weight}")
    print(f"Iterations: {classifier.n_iter_[0]}")

    # Examine misclassified training pairs
    results = df.copy()

    results["prediction"] = predictions
    results["matching_score"] = probabilities

    errors = results[
        results[TARGET] != results["prediction"]
    ]

    print("\nMisclassified training pairs")
    print("-" * 60)

    print(f"Total errors: {len(errors)}")

    display_columns = [
        "mention_id_a",
        "mention_id_b",
        TARGET,
        "prediction",
        "matching_score"
    ]

    if errors.empty:

        print("No classification errors.")

    else:

        print(
            errors[display_columns]
            .round(4)
            .to_string(index=False)
        )

    print("\nLogistic Regression assessment completed.")


if __name__ == "__main__":
    main()