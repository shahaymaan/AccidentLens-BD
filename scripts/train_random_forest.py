import pandas as pd

from sklearn.ensemble import RandomForestClassifier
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


# Construct reusable Random Forest pipeline
def build_random_forest_model():

    return Pipeline([
        (
            "preprocessor",
            build_preprocessor(scale=False)
        ),
        (
            "classifier",
            RandomForestClassifier(
                n_estimators=200,
                max_depth=5,
                min_samples_split=4,
                min_samples_leaf=2,
                max_features="sqrt",
                class_weight="balanced",
                random_state=42,
                n_jobs=-1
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

    print("AccidentLens BD - Random Forest")
    print("-" * 60)

    print(f"Training observations: {len(X_train)}")
    print(f"Original features: {len(FEATURES)}")

    # Construct and train the pipeline
    model = build_random_forest_model()

    model.fit(X_train, y_train)

    print("\nModel training completed.")

    # Generate training predictions
    predictions = model.predict(X_train)

    probabilities = model.predict_proba(
        X_train
    )[:, 1]

    # Calculate evaluation metrics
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
        "Random Forest - Training performance",
        metrics
    )

    # Inspect model configuration
    classifier = model.named_steps["classifier"]

    print("\nModel information")
    print("-" * 60)

    print(f"Number of trees: {classifier.n_estimators}")
    print(f"Maximum depth: {classifier.max_depth}")
    print(f"Minimum leaf size: {classifier.min_samples_leaf}")
    print(f"Class weight: {classifier.class_weight}")
    print(f"Random state: {classifier.random_state}")

    # Inspect preliminary feature importance
    feature_names = (
        model.named_steps["preprocessor"]
        .get_feature_names_out()
    )

    importance = pd.Series(
        classifier.feature_importances_,
        index=feature_names
    ).sort_values(ascending=False)

    print("\nImpurity-based feature importance")
    print("-" * 60)

    print(importance.round(4).to_string())

    # Examine incorrectly classified training pairs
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

    print("\nRandom Forest assessment completed.")


if __name__ == "__main__":
    main()