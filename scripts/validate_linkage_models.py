
import numpy as np
import pandas as pd

from collections import defaultdict

from sklearn.model_selection import LeaveOneGroupOut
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


# Construct groups using connected candidate pairs
def build_candidate_groups(df):

    graph = defaultdict(set)

    for a, b in zip(
        df["mention_id_a"],
        df["mention_id_b"]
    ):

        graph[a].add(b)
        graph[b].add(a)

    mention_groups = {}
    group_id = 0

    # Find connected components
    for mention in sorted(graph):

        if mention in mention_groups:
            continue

        group_id += 1
        stack = [mention]

        while stack:

            current = stack.pop()

            if current in mention_groups:
                continue

            mention_groups[current] = group_id

            stack.extend(
                graph[current]
                - mention_groups.keys()
            )

    groups_a = df["mention_id_a"].map(
        mention_groups
    )

    groups_b = df["mention_id_b"].map(
        mention_groups
    )

    # Both mentions must belong to the same group
    assert (groups_a == groups_b).all()

    return groups_a


# Retrieve mentions from a pair dataset
def get_mentions(df):

    return (
        set(df["mention_id_a"])
        | set(df["mention_id_b"])
    )


def main():

    # Use training candidates only
    df = pd.read_csv(
        DATA_DIR / "train_candidates.csv"
    )

    X = df[FEATURES]
    y = df[TARGET]

    groups = build_candidate_groups(df)

    print("AccidentLens BD - Internal Model Validation")
    print("-" * 60)

    print(f"Training candidates: {len(df)}")
    print(f"Connected components: {groups.nunique()}")

    if groups.nunique() < 2:

        raise ValueError(
            "Insufficient groups for internal validation."
        )

    # Inspect group composition
    group_summary = pd.DataFrame({
        "Group": groups,
        "Target": y
    })

    group_summary = (
        group_summary.groupby("Group")["Target"]
        .agg(["count", "sum"])
    )

    group_summary.columns = [
        "Candidates",
        "Positive"
    ]

    group_summary["Negative"] = (
        group_summary["Candidates"]
        - group_summary["Positive"]
    )

    print("\nConnected component distribution")
    print("-" * 60)

    print(group_summary.to_string())

    # Initialize out-of-fold predictions
    predictions = {
        "Majority class": np.zeros(
            len(df), dtype=int
        ),
        "Rule-based": np.full(
            len(df), -1, dtype=int
        ),
        "Logistic Regression": np.full(
            len(df), -1, dtype=int
        ),
        "Random Forest": np.full(
            len(df), -1, dtype=int
        )
    }

    scores = {
        "Logistic Regression": np.full(
            len(df), np.nan
        ),
        "Random Forest": np.full(
            len(df), np.nan
        )
    }

    model_builders = {
        "Logistic Regression": build_logistic_model,
        "Random Forest": build_random_forest_model
    }

    validation_count = np.zeros(
        len(df), dtype=int
    )

    logo = LeaveOneGroupOut()

    # Event-separated internal validation
    for fold, (fit_idx, val_idx) in enumerate(
        logo.split(X, y, groups),
        start=1
    ):

        X_fit = X.iloc[fit_idx]
        y_fit = y.iloc[fit_idx]

        X_val = X.iloc[val_idx]
        y_val = y.iloc[val_idx]

        fit_df = df.iloc[fit_idx]
        val_df = df.iloc[val_idx]

        # Verify mention-level separation
        overlap = (
            get_mentions(fit_df)
            & get_mentions(val_df)
        )

        assert not overlap

        if y_fit.nunique() != 2:

            raise ValueError(
                f"Fold {fold} fitting data lacks one class."
            )

        validation_count[val_idx] += 1

        print(f"\nValidation fold {fold}")
        print("-" * 60)

        print(f"Fitting pairs: {len(fit_idx)}")
        print(f"Validation pairs: {len(val_idx)}")
        print(f"Validation positives: {int(y_val.sum())}")
        print(f"Validation negatives: {int((y_val == 0).sum())}")
        print(f"Overlapping mentions: {len(overlap)}")

        # Rule-based baseline
        predictions["Rule-based"][val_idx] = (
            rule_based_predict(val_df)
            .to_numpy()
        )

        # Fit supervised models separately
        for name, builder in model_builders.items():

            model = builder()

            model.fit(X_fit, y_fit)

            predictions[name][val_idx] = (
                model.predict(X_val)
            )

            scores[name][val_idx] = (
                model.predict_proba(X_val)[:, 1]
            )

            errors = (
                predictions[name][val_idx]
                != y_val.to_numpy()
            ).sum()

            print(f"{name} errors: {errors}")

    # Every observation must be validated once
    assert (validation_count == 1).all()

    for values in predictions.values():
        assert not (values == -1).any()

    for values in scores.values():
        assert not np.isnan(values).any()

    # Calculate pooled out-of-fold metrics
    comparison = {}

    print("\nPooled out-of-fold performance")
    print("=" * 60)

    for name, y_pred in predictions.items():

        metrics = evaluate_predictions(
            y,
            y_pred
        )

        if name in scores:

            metrics["ROC-AUC"] = roc_auc_score(
                y,
                scores[name]
            )

            metrics["Average precision"] = (
                average_precision_score(
                    y,
                    scores[name]
                )
            )

        comparison[name] = metrics

        print_metrics(name, metrics)

    print("\nModel comparison")
    print("=" * 60)

    print(
        pd.DataFrame(comparison)
        .round(4)
        .to_string()
    )

    # Examine validation errors
    for name, y_pred in predictions.items():

        if name == "Majority class":
            continue

        results = df.copy()

        results["prediction"] = y_pred

        if name in scores:
            results["matching_score"] = scores[name]

        errors = results[
            results[TARGET] != results["prediction"]
        ]

        columns = [
            "mention_id_a",
            "mention_id_b",
            TARGET,
            "prediction"
        ]

        if name in scores:
            columns.append("matching_score")

        print(f"\n{name} - validation errors")
        print("-" * 60)

        print(f"Total errors: {len(errors)}")

        if not errors.empty:

            print(
                errors[columns]
                .round(4)
                .to_string(index=False)
            )

    
    # Classification threshold optimization
    print("\nClassification threshold optimization")
    print("=" * 60)

    thresholds = np.arange(50, 100) / 100

    selected_thresholds = {}

    for name, model_scores in scores.items():

        threshold_results = []

        for threshold in thresholds:

            y_pred = (
                model_scores >= threshold
            ).astype(int)

            metrics = evaluate_predictions(
                y,
                y_pred
            )

            threshold_results.append({
                "Threshold": float(threshold),
                **metrics
            })

        results_table = pd.DataFrame(
            threshold_results
        )

        # Rank thresholds by F1, precision and threshold
        ranked_results = results_table.sort_values(
            by=[
                "F1-score",
                "Precision",
                "Threshold"
            ],
            ascending=[False, False, False]
        )

        best = ranked_results.iloc[0]

        selected_thresholds[name] = {
            "Threshold": best["Threshold"],
            "Accuracy": best["Accuracy"],
            "Precision": best["Precision"],
            "Recall": best["Recall"],
            "F1-score": best["F1-score"],
            "Balanced accuracy": best["Balanced accuracy"],
            "False positives": int(best["False positives"]),
            "False negatives": int(best["False negatives"])
        }

        display_columns = [
            "Threshold",
            "Accuracy",
            "Precision",
            "Recall",
            "F1-score",
            "False positives",
            "False negatives"
        ]

        print(f"\n{name} - Threshold sensitivity")
        print("-" * 60)

        selected_rows = results_table[
            results_table["Threshold"].isin([
                0.50, 0.60, 0.70, 0.80,
                0.85, 0.90, 0.95, 0.99
            ])
        ]

        print(
            selected_rows[display_columns]
            .round(4)
            .to_string(index=False)
        )

        print("\nTop five thresholds")
        print("-" * 60)

        print(
            ranked_results[display_columns]
            .head(5)
            .round(4)
            .to_string(index=False)
        )

        print(
            f"\nSelected threshold: "
            f"{best['Threshold']:.2f}"
        )

    print("\nOptimized model comparison")
    print("=" * 60)

    print(
        pd.DataFrame(selected_thresholds)
        .round(4)
        .to_string()
    )

    print("\nInternal model validation completed.")



if __name__ == "__main__":
    main()