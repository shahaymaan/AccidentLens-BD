import pandas as pd
from pathlib import Path

from sklearn.metrics import (
    accuracy_score,
    precision_score,
    recall_score,
    f1_score,
    balanced_accuracy_score,
    confusion_matrix
)


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "raw"

TARGET = "same_accident"


# Rule-based classifier
def rule_based_predict(df):

    date_condition = (
        df["date_difference_days"] <= 1
    )

    district_condition = (
        df["district_match"] == 1
    )

    category_condition = (
        df["category_match"] == 1
    )

    similarity_condition = (
        (df["location_similarity"] >= 0.45)
        | (df["vehicle_similarity"] >= 0.50)
    )

    predictions = (
        date_condition
        & district_condition
        & category_condition
        & similarity_condition
    )

    return predictions.fillna(False).astype(int)


# Reusable classification evaluation
def evaluate_predictions(y_true, y_pred):

    tn, fp, fn, tp = confusion_matrix(
        y_true,
        y_pred,
        labels=[0, 1]
    ).ravel()

    return {
        "Accuracy": accuracy_score(
            y_true, y_pred
        ),
        "Precision": precision_score(
            y_true, y_pred, zero_division=0
        ),
        "Recall": recall_score(
            y_true, y_pred, zero_division=0
        ),
        "F1-score": f1_score(
            y_true, y_pred, zero_division=0
        ),
        "Balanced accuracy": balanced_accuracy_score(
            y_true, y_pred
        ),
        "True negatives": int(tn),
        "False positives": int(fp),
        "False negatives": int(fn),
        "True positives": int(tp)
    }


# Display evaluation results
def print_metrics(name, metrics):

    print(f"\n{name}")
    print("-" * 60)

    for metric, value in metrics.items():

        if isinstance(value, int):
            print(f"{metric}: {value}")

        else:
            print(f"{metric}: {value:.4f}")


def main():

    # Load training data only
    df = pd.read_csv(
        DATA_DIR / "train_candidates.csv"
    )

    y_train = df[TARGET]

    print("AccidentLens BD - Baseline Classification")
    print("-" * 60)

    print(f"Training candidates: {len(df)}")
    print(f"Positive pairs: {int(y_train.sum())}")
    print(
        f"Negative pairs: "
        f"{int((y_train == 0).sum())}"
    )

    # Baseline 1: predict every pair as different
    majority_predictions = pd.Series(
        0,
        index=df.index
    )

    majority_metrics = evaluate_predictions(
        y_train,
        majority_predictions
    )

    print_metrics(
        "Majority-class baseline",
        majority_metrics
    )

    # Baseline 2: domain-knowledge rules
    rule_predictions = rule_based_predict(df)

    rule_metrics = evaluate_predictions(
        y_train,
        rule_predictions
    )

    print_metrics(
        "Rule-based baseline",
        rule_metrics
    )

    # Compare baseline performance
    comparison = pd.DataFrame({
        "Majority class": majority_metrics,
        "Rule-based": rule_metrics
    })

    print("\nBaseline comparison")
    print("-" * 60)

    print(
        comparison.round(4).to_string()
    )

    # Examine incorrectly classified pairs
    results = df.copy()

    results["prediction"] = rule_predictions

    errors = results[
        results[TARGET] != results["prediction"]
    ]

    display_columns = [
        "mention_id_a",
        "mention_id_b",
        "date_difference_days",
        "district_match",
        "upazila_match",
        "category_match",
        "location_similarity",
        "vehicle_similarity",
        TARGET,
        "prediction"
    ]

    print("\nRule-based classification errors")
    print("-" * 60)

    print(f"Total errors: {len(errors)}")

    if errors.empty:

        print("No classification errors.")

    else:

        print(
            errors[display_columns]
            .to_string(index=False)
        )

    print("\nBaseline assessment completed.")


if __name__ == "__main__":
    main()