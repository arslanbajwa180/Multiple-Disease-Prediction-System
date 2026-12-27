
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

INPUT_PATH = PROJECT_ROOT / "datasets" / "processed.cleveland.data"
OUTPUT_PATH = PROJECT_ROOT / "datasets" / "heart.csv"

columns = [
    "age",
    "sex",
    "cp",
    "trestbps",
    "chol",
    "fbs",
    "restecg",
    "thalach",
    "exang",
    "oldpeak",
    "slope",
    "ca",
    "thal",
    "target"
]

df = pd.read_csv(
    INPUT_PATH,
    header=None,
    names=columns,
    na_values="?"
)

# Remove rows containing missing values
df = df.dropna()

# Convert disease severity into binary classification:
# 0 = no disease, 1-4 = disease present
df["target"] = (df["target"] > 0).astype(int)

OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
df.to_csv(OUTPUT_PATH, index=False)

print("Heart dataset prepared successfully!")
print("Dataset shape:", df.shape)
print("\nTarget distribution:")
print(df["target"].value_counts())
print("\nSaved to:", OUTPUT_PATH)
