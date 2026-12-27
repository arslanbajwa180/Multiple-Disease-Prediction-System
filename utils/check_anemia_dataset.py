
import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = PROJECT_ROOT / "datasets" / "anemia.xlsx"

df = pd.read_excel(DATASET_PATH)

print("Dataset shape:", df.shape)

print("\nColumn names:")
print(df.columns.tolist())

print("\nFirst 5 rows:")
print(df.head())

print("\nData types:")
print(df.dtypes)

print("\nMissing values:")
print(df.isnull().sum())

print("\nUnique values in each column:")
for column in df.columns:
    print(column, ":", df[column].nunique())
print("\nGender values:")
print(df["Gender "].value_counts())

print("\nDecision class counts:")
print(df["Decision_Class"].value_counts())

print("\nSample records grouped by class:")
print(
    df.groupby("Decision_Class")[
        ["HGB(Hemoglobin)", "RBC", "PCV/HCT"]
    ].mean()
)

print("\nRows with missing values:")
print(df[df.isnull().any(axis=1)])

print("\nHemoglobin ranges by class:")
print(
    df.groupby("Decision_Class")["HGB(Hemoglobin)"]
    .agg(["min", "max", "mean", "median"])
)

print("\nRecords with lowest hemoglobin:")
print(
    df.nsmallest(10, "HGB(Hemoglobin)")[
        ["Gender ", "Age ", "HGB(Hemoglobin)", "Decision_Class"]
    ]
)