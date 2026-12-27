
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = PROJECT_ROOT / "datasets" / "diabetes.csv"

df = pd.read_csv(DATASET_PATH)

print("Missing values in each column:")
print(df.isnull().sum())

print("\nOutcome distribution:")
print(df["Outcome"].value_counts())

print("\nZero values in medical columns:")
columns = [
    "Glucose",
    "BloodPressure",
    "SkinThickness",
    "Insulin",
    "BMI"
]

for column in columns:
    print(f"{column}: {(df[column] == 0).sum()}")

