import pandas as pd
from pathlib import Path
from collections import Counter, defaultdict
import random

DATA_PATH = (
    Path(__file__).parent / "data" /"data"/
    "AMR Data (pivoted).csv"
)

CATEGORIES = [
    "0_1", "1_5", "5_10",
    "10_25", "25_50", "50+"
]

MEASURES = [
    "AMR_18", "AMR_19", "AMR_20",
    "AMR_21", "AMR_22", "AMR_23"
]


def load_records():
    df = pd.read_csv(DATA_PATH)

    df = df[
        df["Measure code"].isin(MEASURES)
    ].copy()

    df = df[
        df["PROPORTION_CATEGORICAL"].isin(CATEGORIES)
    ]

    df = df[df["2016"] == 1]

    return df.dropna(
        subset=["COUNTRY_REGION", "Measure code"]
    ).drop_duplicates(
        subset=["COUNTRY_REGION", "Measure code"]
    ).reset_index(drop=True)


def majority_predict(train, measure):
    subset = train[
        train["Measure code"] == measure
    ]

    if subset.empty:
        subset = train

    if subset.empty:
        return None

    return Counter(
        subset["PROPORTION_CATEGORICAL"]
    ).most_common(1)[0][0]


def evaluate_model(records):

    countries = list(
        records["COUNTRY_REGION"].unique()
    )

    random.Random(42).shuffle(countries)

    split = int(len(countries) * 0.75)

    train_countries = set(countries[:split])
    test_countries = set(countries[split:])

    train = records[
        records["COUNTRY_REGION"].isin(train_countries)
    ]

    test = records[
        records["COUNTRY_REGION"].isin(test_countries)
    ]

    correct = 0
    total = 0

    predictions = []

    for _, row in test.iterrows():

        predicted = majority_predict(
            train,
            row["Measure code"]
        )

        actual = row["PROPORTION_CATEGORICAL"]

        if predicted is None:
            continue

        predictions.append((actual, predicted))

        if predicted == actual:
            correct += 1

        total += 1

    accuracy = (
        correct / total * 100
        if total else 0
    )

    print("\n========== BIOTRACK MODEL EVALUATION ==========")
    print("Training countries:", len(train_countries))
    print("Testing countries:", len(test_countries))
    print("Records tested:", total)
    print("Correct predictions:", correct)
    print("Accuracy:", round(accuracy, 2), "%")

    # Per-category evaluation
    print("\nCATEGORY PERFORMANCE")

    for category in CATEGORIES:

        actual_count = sum(
            1 for actual, _ in predictions
            if actual == category
        )

        predicted_count = sum(
            1 for _, predicted in predictions
            if predicted == category
        )

        true_positive = sum(
            1 for actual, predicted in predictions
            if actual == category and predicted == category
        )

        precision = (
            true_positive / predicted_count
            if predicted_count else 0
        )

        recall = (
            true_positive / actual_count
            if actual_count else 0
        )

        f1 = (
            2 * precision * recall / (precision + recall)
            if precision + recall else 0
        )

        print(
            category,
            "| Precision:", round(precision * 100, 2),
            "| Recall:", round(recall * 100, 2),
            "| F1:", round(f1 * 100, 2)
        )

    return train, accuracy


def predict_category(records, country, measure):

    predicted = majority_predict(
        records,
        measure
    )

    return predicted


if __name__ == "__main__":

    records = load_records()

    print("BioTrack model ready!")
    print("Usable records:", len(records))
    print(
        "Countries:",
        records["COUNTRY_REGION"].nunique()
    )

    train, accuracy = evaluate_model(records)

    result = predict_category(
        train,
        "IND",
        "AMR_19"
    )

    print("\nSAMPLE PREDICTION")
    print("Country: IND")
    print("Indicator: AMR_19")
    print("Estimated category:", result)