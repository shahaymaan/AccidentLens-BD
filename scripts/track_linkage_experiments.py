import os
import hashlib
import joblib
import mlflow
import numpy as np
import pandas as pd
import sklearn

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
    evaluate_predictions
)

from scripts.train_logistic import build_logistic_model
from scripts.train_random_forest import build_random_forest_model

from scripts.validate_linkage_models import (
    build_candidate_groups,
    get_mentions
)

from scripts.evaluate_linkage_models import (
    LR_THRESHOLD,
    RF_THRESHOLD
)

from scripts.save_linkage_model import MODEL_PATH


EXPERIMENT_NAME = "AccidentLens-BD-Record-Linkage"

TRACKING_URI = "sqlite:////app/tracking/mlflow.db"

ARTIFACT_LOCATION = "file:///app/tracking/artifacts"


# Calculate evaluation metrics
def calculate_metrics(y_true, predictions, scores=None):

    metrics = evaluate_predictions(
        y_true,
        predictions
    )

    if scores is not None:

        metrics["ROC-AUC"] = roc_auc_score(
            y_true, scores
        )

        metrics["Average precision"] = (
            average_precision_score(
                y_true, scores
            )
        )

    return metrics


# Store metrics with evaluation-stage prefixes
def log_stage(stage, metrics):

    formatted = {
        f"{stage}_{name.lower().replace(' ', '_').replace('-', '_')}":
        float(value)
        for name, value in metrics.items()
    }

    mlflow.log_metrics(formatted)


# Generate event-separated out-of-fold matching scores
def generate_oof_scores(df, builder):

    X = df[FEATURES]
    y = df[TARGET]

    groups = build_candidate_groups(df)

    scores = np.full(len(df), np.nan)

    logo = LeaveOneGroupOut()

    for fit_idx, val_idx in logo.split(X, y, groups):

        fit_df = df.iloc[fit_idx]
        val_df = df.iloc[val_idx]

        assert not (
            get_mentions(fit_df)
            & get_mentions(val_df)
        )

        model = builder()

        model.fit(
            X.iloc[fit_idx],
            y.iloc[fit_idx]
        )

        scores[val_idx] = model.predict_proba(
            X.iloc[val_idx]
        )[:, 1]

    assert not np.isnan(scores).any()

    return scores


def main():

    # Load reference datasets
    training_path = DATA_DIR / "train_candidates.csv"

    train = pd.read_csv(training_path)

    test = pd.read_csv(
        DATA_DIR / "test_candidates.csv"
    )

    assert not (
        get_mentions(train)
        & get_mentions(test)
    )

    X_train = train[FEATURES]
    y_train = train[TARGET]

    X_test = test[FEATURES]
    y_test = test[TARGET]

    dataset_hash = hashlib.sha256(
        training_path.read_bytes()
    ).hexdigest()

    # Verify the saved model artifact
    artifact = joblib.load(MODEL_PATH)

    assert artifact["features"] == FEATURES
    assert artifact["threshold"] == LR_THRESHOLD

    assert (
        artifact["training_dataset_sha256"]
        == dataset_hash
    )

    assert (
        artifact["sklearn_version"]
        == sklearn.__version__
    )

    # Configure persistent MLflow storage
    mlflow.set_tracking_uri(TRACKING_URI)

    experiment = mlflow.get_experiment_by_name(
        EXPERIMENT_NAME
    )

    if experiment is None:

        mlflow.create_experiment(
            EXPERIMENT_NAME,
            artifact_location=ARTIFACT_LOCATION
        )

    mlflow.set_experiment(EXPERIMENT_NAME)

    common_parameters = {
        "training_candidates": len(train),
        "training_positive_pairs": int(y_train.sum()),
        "testing_candidates": len(test),
        "original_features": len(FEATURES),
        "candidate_date_window": 2,
        "validation_groups": build_candidate_groups(train).nunique(),
        "training_dataset_sha256": dataset_hash,
        "sklearn_version": sklearn.__version__
    }

    source_commit = os.getenv(
        "ACCIDENTLENS_MODEL_COMMIT",
        "not_provided"
    )

    print("AccidentLens BD - MLflow Tracking")
    print("=" * 60)

    # Record the two baseline classifiers
    baselines = {
        "Majority-class baseline": (
            np.zeros(len(train), dtype=int),
            np.zeros(len(test), dtype=int)
        ),
        "Rule-based baseline": (
            rule_based_predict(train),
            rule_based_predict(test)
        )
    }

    for name, (train_pred, test_pred) in baselines.items():

        with mlflow.start_run(run_name=name):

            mlflow.log_params(common_parameters)

            mlflow.log_param("model_name", name)

            mlflow.set_tag("model_code_commit", source_commit)
            mlflow.set_tag("selected_model", "false")

            if name == "Rule-based baseline":

                mlflow.log_params({
                    "maximum_date_difference": 1,
                    "minimum_location_similarity": 0.45,
                    "minimum_vehicle_similarity": 0.50
                })

            train_metrics = calculate_metrics(
                y_train, train_pred
            )

            log_stage("training", train_metrics)

            # Fixed baseline rules produce the same
            # predictions across validation folds
            log_stage("validation", train_metrics)

            log_stage(
                "testing",
                calculate_metrics(y_test, test_pred)
            )

            print(f"Recorded: {name}")

    # Supervised ML configurations
    configurations = {
        "Logistic Regression": {
            "builder": build_logistic_model,
            "threshold": LR_THRESHOLD
        },
        "Random Forest": {
            "builder": build_random_forest_model,
            "threshold": RF_THRESHOLD
        }
    }

    for name, config in configurations.items():

        builder = config["builder"]

        # Reproduce internal validation scores
        oof_scores = generate_oof_scores(
            train, builder
        )

        # Fit the complete training dataset
        model = builder()

        model.fit(X_train, y_train)

        if name == "Logistic Regression":

            # Check compatibility with the saved model
            saved_model = artifact["pipeline"]

            np.testing.assert_allclose(
                model.predict_proba(X_train),
                saved_model.predict_proba(X_train),
                rtol=1e-9,
                atol=1e-9
            )

            model = saved_model

            print("Saved model compatibility: PASSED")

        train_scores = model.predict_proba(
            X_train
        )[:, 1]

        test_scores = model.predict_proba(
            X_test
        )[:, 1]

        thresholds = {
            "Default": 0.50,
            "Optimized": config["threshold"]
        }

        for stage, threshold in thresholds.items():

            run_name = f"{name} - {stage}"

            selected = (
                name == "Logistic Regression"
                and stage == "Optimized"
            )

            with mlflow.start_run(run_name=run_name):

                mlflow.log_params(common_parameters)

                mlflow.log_params({
                    "model_name": name,
                    "classification_threshold": threshold,
                    "threshold_configuration": stage
                })

                classifier = model.named_steps["classifier"]

                mlflow.log_params(
                    classifier.get_params(deep=False)
                )

                mlflow.set_tag(
                    "model_code_commit",
                    source_commit
                )

                mlflow.set_tag(
                    "selected_model",
                    str(selected).lower()
                )

                # Training performance
                log_stage(
                    "training",
                    calculate_metrics(
                        y_train,
                        (train_scores >= threshold).astype(int),
                        train_scores
                    )
                )

                # Out-of-fold validation performance
                log_stage(
                    "validation",
                    calculate_metrics(
                        y_train,
                        (oof_scores >= threshold).astype(int),
                        oof_scores
                    )
                )

                # Preserve the original held-out
                # evaluation configurations
                if stage == "Optimized":

                    log_stage(
                        "testing",
                        calculate_metrics(
                            y_test,
                            (test_scores >= threshold).astype(int),
                            test_scores
                        )
                    )

                if selected:

                    mlflow.log_param(
                        "model_version",
                        artifact["model_version"]
                    )

                    mlflow.log_artifact(
                        str(MODEL_PATH),
                        artifact_path="model"
                    )

                print(f"Recorded: {run_name}")

    print("\nMLflow experiment tracking completed.")
    print(f"Experiment: {EXPERIMENT_NAME}")
    print(f"Tracking database: {TRACKING_URI}")


if __name__ == "__main__":
    main()