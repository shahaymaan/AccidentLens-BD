import numpy as np
import pandas as pd

from sklearn.metrics import (
    roc_auc_score,
    average_precision_score
)

from scripts.linkage_preprocessing import (
    DATA_DIR,
    FEATURES,
    TARGET
)

from scripts.linkage_baseline import (
    rule_based_predict,
    evaluate_predictions,
    print_metrics
)

from scripts.train_logistic import (
    build_logistic_model
)

from scripts.train_random_forest import (
    build_random_forest_model
)


# Thresholds selected using training data only
LR_THRESHOLD = 0.93
RF_THRESHOLD = 0.72

PAIR_IDS = [
    "mention_id_a",
    "mention_id_b"
]


def get_mentions(df):

    return (
        set(df["mention_id_a"])
        | set(df["mention_id_b"])
    )


def main():

    # Load training and held-out testing datasets
    train = pd.read_csv(
        DATA_DIR / "train_candidates.csv"
    )

    test = pd.read_csv(
        DATA_DIR / "test_candidates.csv"
    )

    all_test_pairs = pd.read_csv(
        DATA_DIR / "test_pairs.csv"
    )

    X_train = train[FEATURES]
    y_train = train[TARGET]

    X_test = test[FEATURES]
    y_test = test[TARGET]

    # Verify separation
    overlap = (
        get_mentions(train)
        & get_mentions(all_test_pairs)
    )

    assert not overlap

    print("AccidentLens BD - Held-Out Evaluation")
    print("=" * 60)

    print(f"Training candidates: {len(train)}")
    print(f"Testing candidates: {len(test)}")
    print(f"Testing positives: {int(y_test.sum())}")
    print(f"Testing negatives: {int((y_test == 0).sum())}")
    print(f"Overlapping mentions: {len(overlap)}")

    # 1. Evaluate candidate filtering
    total_positives = int(
        all_test_pairs[TARGET].sum()
    )

    retained_positives = int(y_test.sum())

    candidate_recall = (
        retained_positives / total_positives
    )

    reduction_rate = (
        1 - len(test) / len(all_test_pairs)
    )

    print("\nCandidate filtering performance")
    print("-" * 60)

    print(f"All testing pairs: {len(all_test_pairs)}")
    print(f"Retained candidates: {len(test)}")
    print(f"Total positive pairs: {total_positives}")
    print(f"Retained positive pairs: {retained_positives}")
    print(f"Candidate recall: {candidate_recall:.4f}")
    print(f"Pair reduction rate: {reduction_rate:.4f}")

    # 2. Generate baseline predictions
    predictions = {
        "Majority class": np.zeros(
            len(test), dtype=int
        ),
        "Rule-based": rule_based_predict(
            test
        ).to_numpy()
    }

    scores = {}

    # 3. Define fixed ML configurations
    configurations = {
        "Logistic Regression": (
            build_logistic_model,
            LR_THRESHOLD
        ),
        "Random Forest": (
            build_random_forest_model,
            RF_THRESHOLD
        )
    }

    # 4. Train using all training candidates
    for name, (builder, threshold) in configurations.items():

        model = builder()

        model.fit(X_train, y_train)

        scores[name] = model.predict_proba(
            X_test
        )[:, 1]

        predictions[name] = (
            scores[name] >= threshold
        ).astype(int)

        print(
            f"\n{name} fitted successfully. "
            f"Fixed threshold: {threshold:.2f}"
        )

    # 5. Compare held-out candidate performance
    comparison = {}

    for name, y_pred in predictions.items():

        metrics = evaluate_predictions(
            y_test,
            y_pred
        )

        if name in scores:

            metrics["ROC-AUC"] = roc_auc_score(
                y_test,
                scores[name]
            )

            metrics["Average precision"] = (
                average_precision_score(
                    y_test,
                    scores[name]
                )
            )

        comparison[name] = metrics

        print_metrics(name, metrics)

    print("\nHeld-out model comparison")
    print("=" * 60)

    print(
        pd.DataFrame(comparison)
        .round(4)
        .to_string()
    )

    # 6. Inspect classification errors
    for name, y_pred in predictions.items():

        if name == "Majority class":
            continue

        results = test.copy()

        results["prediction"] = y_pred

        columns = PAIR_IDS + [
            TARGET,
            "prediction"
        ]

        if name in scores:

            results["matching_score"] = scores[name]

            columns.append("matching_score")

        errors = results[
            results[TARGET] != results["prediction"]
        ]

        print(f"\n{name} - Testing errors")
        print("-" * 60)

        print(f"Total errors: {len(errors)}")

        if not errors.empty:

            print(
                errors[columns]
                .round(4)
                .to_string(index=False)
            )

    # 7. End-to-end Logistic Regression evaluation
    candidate_results = test[PAIR_IDS].copy()

    candidate_results["prediction"] = (
        predictions["Logistic Regression"]
    )

    # Noncandidate pairs are classified as nonmatches
    full_results = all_test_pairs.merge(
        candidate_results,
        on=PAIR_IDS,
        how="left",
        validate="one_to_one"
    )

    full_results["prediction"] = (
        full_results["prediction"]
        .fillna(0)
        .astype(int)
    )

    full_metrics = evaluate_predictions(
        full_results[TARGET],
        full_results["prediction"]
    )

    print_metrics(
        "End-to-end Logistic Regression performance",
        full_metrics
    )

    print("\nHeld-out model evaluation completed.")


if __name__ == "__main__":
    main()