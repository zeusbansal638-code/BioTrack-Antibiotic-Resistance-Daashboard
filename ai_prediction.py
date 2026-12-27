import pandas as pd
from pathlib import Path

DATA_PATH = (
    Path(__file__).parent / "data" /"data"/
    "AMR Data (pivoted).csv"
)

def train_model():
    df = pd.read_csv(DATA_PATH)

    df = df.dropna(subset=[
        "Measure code",
        "COUNTRY_REGION",
        "PROPORTION_CATEGORICAL"
    ])

    df = df[df["Measure code"].isin([
        "AMR_18", "AMR_19", "AMR_20",
        "AMR_21", "AMR_22", "AMR_23"
    ])]

    if df.empty:
        raise ValueError("No resistance records found.")

    results = (
        df.groupby([
            "Measure code",
            "COUNTRY_REGION",
            "PROPORTION_CATEGORICAL"
        ])
        .size()
        .reset_index(name="Count")
    )

    return results


if __name__ == "__main__":
    results = train_model()

    print("BioTrack analysis completed!")
    print(results.head(10))
    