
import pandas as pd
from pathlib import Path


# Project paths
PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = PROJECT_ROOT / "data" / "raw"

# Define independent variables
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


def main():

    # Load training data only
    df = pd.read_csv(
        DATA_DIR / "train_candidates.csv"
    )

    X = df[FEATURES]
    y = df[TARGET]

    print("AccidentLens BD - Training Dataset EDA")
    print("-" * 60)

    # 1. Dataset overview
    print("\nDataset overview")
    print("-" * 60)

    print(f"Observations: {len(df)}")
    print(f"Independent variables: {X.shape[1]}")
    print(f"Dependent variables: 1")
    print(f"Duplicate rows: {df.duplicated().sum()}")

    print("\nFeature data types")
    print(X.dtypes.to_string())

    # 2. Target distribution
    print("\nTarget distribution")
    print("-" * 60)

    target_summary = pd.DataFrame({
        "Count": y.value_counts().sort_index(),
        "Percentage": (
            y.value_counts(normalize=True)
            .sort_index() * 100
        )
    })

    print(target_summary.round(2).to_string())

    # 3. Missing-value assessment
    print("\nMissing values")
    print("-" * 60)

    missing_summary = pd.DataFrame({
        "Missing": X.isna().sum(),
        "Percentage": X.isna().mean() * 100
    })

    print(missing_summary.round(2).to_string())

    # 4. Descriptive statistics
    print("\nDescriptive statistics")
    print("-" * 60)

    print(
        X.describe()
        .transpose()
        .round(3)
        .to_string()
    )

    # 5. Class-wise descriptive statistics
    print("\nClass-wise feature means")
    print("-" * 60)

    class_means = (
        df.groupby(TARGET)[FEATURES]
        .mean()
        .transpose()
    )

    class_means.columns = [
        "Different accident",
        "Same accident"
    ]

    print(class_means.round(3).to_string())

    print("\nClass-wise feature medians")
    print("-" * 60)

    class_medians = (
        df.groupby(TARGET)[FEATURES]
        .median()
        .transpose()
    )

    class_medians.columns = [
        "Different accident",
        "Same accident"
    ]

    print(class_medians.round(3).to_string())

    # 6. Missingness by target class
    print("\nClass-wise missingness (%)")
    print("-" * 60)

    missing_by_class = (
        X.isna()
        .groupby(y)
        .mean()
        .transpose() * 100
    )

    missing_by_class.columns = [
        "Different accident",
        "Same accident"
    ]

    print(missing_by_class.round(2).to_string())

    # 7. Correlation assessment
    print("\nSpearman feature correlation matrix")
    print("-" * 60)

    correlation_matrix = X.corr(
        method="spearman"
    )

    print(
        correlation_matrix
        .round(3)
        .to_string()
    )

    # 8. Hard-negative analysis
    print("\nPotential hard-negative training pairs")
    print("-" * 60)

    hard_negatives = df[
        (df[TARGET] == 0)
        & (df["date_difference_days"] <= 2)
        & (df["district_match"] == 1)
        & (df["category_match"] == 1)
    ]

    print(f"Total: {len(hard_negatives)}")

    display_columns = [
        "mention_id_a",
        "mention_id_b",
        "date_difference_days",
        "district_match",
        "upazila_match",
        "location_similarity",
        "vehicle_similarity",
        "same_accident"
    ]

    print(
        hard_negatives[display_columns]
        .to_string(index=False)
    )

    print("\nTraining dataset EDA completed.")


if __name__ == "__main__":
    main()