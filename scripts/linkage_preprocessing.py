import pandas as pd
from pathlib import Path

from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import Pipeline


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "raw"


# Independent variables
FEATURES = [
    "date_difference_days",
    "time_difference_minutes",
    "district_match",
    "upazila_match",
    "category_match",
    "location_similarity",
    "vehicle_similarity",
    "fatality_difference",
    "injury_difference"
]

TARGET = "same_accident"


# Construct reusable preprocessing pipeline
def build_preprocessor(scale=False):

    steps = [
        (
            "imputer",
            SimpleImputer(
                strategy="median",
                add_indicator=True,
                keep_empty_features=True
            )
        )
    ]

    if scale:
        steps.append(
            ("scaler", StandardScaler())
        )

    return Pipeline(steps)


# Test preprocessing using training data only
def main():

    df = pd.read_csv(
        DATA_DIR / "train_candidates.csv"
    )

    X_train = df[FEATURES]

    print("AccidentLens BD - ML Preprocessing")
    print("-" * 60)

    print(
        f"Original training shape: "
        f"{X_train.shape}"
    )

    print(
        f"Original missing values: "
        f"{X_train.isna().sum().sum()}"
    )

    # Preprocessing for Random Forest
    rf_preprocessor = build_preprocessor(
        scale=False
    )

    X_rf = rf_preprocessor.fit_transform(
        X_train
    )

    feature_names = (
        rf_preprocessor.get_feature_names_out()
    )

    rf_data = pd.DataFrame(
        X_rf,
        columns=feature_names
    )

    print("\nUnscaled preprocessing")
    print("-" * 60)

    print(f"Transformed shape: {rf_data.shape}")

    print(
        f"Remaining missing values: "
        f"{rf_data.isna().sum().sum()}"
    )

    # Display fitted median values
    imputer = rf_preprocessor.named_steps[
        "imputer"
    ]

    print("\nMedian imputation values")
    print("-" * 60)

    medians = pd.Series(
        imputer.statistics_,
        index=FEATURES
    )

    print(medians.to_string())

    # Display generated features
    print("\nTransformed feature names")
    print("-" * 60)

    for i, name in enumerate(
        feature_names, start=1
    ):
        print(f"{i}. {name}")

    # Preprocessing for Logistic Regression
    lr_preprocessor = build_preprocessor(
        scale=True
    )

    X_lr = lr_preprocessor.fit_transform(
        X_train
    )

    lr_data = pd.DataFrame(
        X_lr,
        columns=(
            lr_preprocessor
            .get_feature_names_out()
        )
    )

    print("\nScaled preprocessing")
    print("-" * 60)

    print(f"Transformed shape: {lr_data.shape}")

    print(
        f"Remaining missing values: "
        f"{lr_data.isna().sum().sum()}"
    )

    print("\nStandardized feature statistics")
    print("-" * 60)

    summary = pd.DataFrame({
        "Mean": lr_data.mean(),
        "Std": lr_data.std(ddof=0)
    })

    print(summary.round(4).to_string())

    print("\nPreprocessing test completed.")


if __name__ == "__main__":
    main()