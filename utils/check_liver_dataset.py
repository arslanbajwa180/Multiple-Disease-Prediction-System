import pandas as pd
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATASET_PATH = PROJECT_ROOT / "datasets" / "liver.csv"

columns = [
    "Age",
    "Gender",
    "Total_Bilirubin",
    "Direct_Bilirubin",
    "Alkaline_Phosphotase",
    "Alamine_Aminotransferase",
    "Aspartate_Aminotransferase",
    "Total_Proteins",
    "Albumin",
    "Albumin_and_Globulin_Ratio",
    "Dataset"
]

df = pd.read_csv(DATASET_PATH, header=None)

# Handle the file whether it contains a header row or not
if str(df.iloc[0, 0]).strip().lower() == "age":
    df = df.iloc[1:].reset_index(drop=True)

df.columns = columns

print("Dataset loaded successfully!")
print("\nDataset shape:", df.shape)

print("\nFirst 5 rows:")
print(df.head())

print("\nMissing values:")
print(df.isnull().sum())

print("\nTarget distribution:")
print(df["Dataset"].value_counts(dropna=False))

print("\nColumn data types:")
print(df.dtypes)