"""Shared input validation for every disease module.

DF-03: the manual-form routes and the report-upload route both call these
functions, so a value read from a report is checked exactly as strictly as
a value typed into the form.

Each function takes a mapping of field name -> raw value (string or number)
and returns the model input, or raises ValueError with a user-facing message.
A missing key raises KeyError, which the routes turn into
"Please fill in all fields."
"""
import math

import pandas as pd

DIABETES_FIELDS = ["Pregnancies", "Glucose", "BloodPressure", "SkinThickness",
                   "Insulin", "BMI", "DiabetesPedigreeFunction", "Age"]

HEART_FIELDS = ["age", "sex", "cp", "trestbps", "chol", "fbs", "restecg",
                "thalach", "exang", "oldpeak", "slope", "ca", "thal"]

LIVER_FIELDS = ["age", "total_bilirubin", "direct_bilirubin", "alkaline_phosphotase",
                "alt", "ast", "total_proteins", "albumin", "ag_ratio"]

ANEMIA_FIELDS = ["age", "rbc", "pcv", "mcv", "mch", "mchc", "rdw", "tlc", "plt", "hgb"]


def _numbers(raw, fields):
    values = []
    for field in fields:
        value = raw[field]                       # KeyError -> "fill in all fields"
        if isinstance(value, str) and not value.strip():
            raise KeyError(field)
        try:
            number = float(value)
        except (TypeError, ValueError):
            raise ValueError("Please enter valid numbers.")
        if not math.isfinite(number):
            raise ValueError("Please enter valid finite numbers.")
        values.append(number)
    return values


def _choice(raw, field, allowed, message):
    value = str(raw[field]).strip().title()
    if value not in allowed:
        raise ValueError(message)
    return value


def validate_diabetes(raw):
    values = _numbers(raw, DIABETES_FIELDS)
    if any(v < 0 for v in values):
        raise ValueError("Values cannot be negative.")
    if values[1] <= 0 or values[2] <= 0 or values[5] <= 0:
        raise ValueError("Glucose, Blood Pressure, and BMI must be greater than zero.")
    if values[7] <= 0:
        raise ValueError("Age must be greater than zero.")
    if values[0] != int(values[0]):
        raise ValueError("Pregnancies must be a whole number.")
    if values[7] != int(values[7]):
        raise ValueError("Age must be a whole number.")
    return values


def validate_heart(raw):
    values = _numbers(raw, HEART_FIELDS)
    if any(v < 0 for v in values):
        raise ValueError("Values cannot be negative.")
    integer_indices = [0, 1, 2, 3, 4, 5, 6, 7, 8, 10, 11, 12]
    if any(values[i] != int(values[i]) for i in integer_indices):
        raise ValueError("Please enter whole numbers in the required fields.")
    if values[0] <= 0 or values[3] <= 0 or values[7] <= 0:
        raise ValueError("Age, blood pressure, and maximum heart rate must be greater than zero.")
    checks = [
        (1, (0, 1), "Sex must be 0 or 1."),
        (2, (1, 2, 3, 4), "Chest pain type must be between 1 and 4."),
        (5, (0, 1), "Fasting blood sugar must be 0 or 1."),
        (6, (0, 1, 2), "Resting ECG must be between 0 and 2."),
        (8, (0, 1), "Exercise-induced angina must be 0 or 1."),
        (10, (1, 2, 3), "Slope must be between 1 and 3."),
        (11, (0, 1, 2, 3), "Number of major vessels must be between 0 and 3."),
        (12, (3, 6, 7), "Thal must be 3, 6, or 7."),
    ]
    for index, allowed, message in checks:
        if values[index] not in allowed:
            raise ValueError(message)
    return values


def validate_liver(raw):
    values = _numbers(raw, LIVER_FIELDS)
    if values[0] <= 0:
        raise ValueError("Age must be greater than zero.")
    if any(v < 0 for v in values[1:]):
        raise ValueError("Medical values cannot be negative.")
    if values[0] != int(values[0]):
        raise ValueError("Age must be a whole number.")
    gender = _choice(raw, "gender", ("Male", "Female"), "Please select a valid gender.")
    return pd.DataFrame([{
        "Age": values[0], "Gender": gender,
        "Total_Bilirubin": values[1], "Direct_Bilirubin": values[2],
        "Alkaline_Phosphotase": values[3], "Alamine_Aminotransferase": values[4],
        "Aspartate_Aminotransferase": values[5], "Total_Proteins": values[6],
        "Albumin": values[7], "Albumin_and_Globulin_Ratio": values[8],
    }])


def validate_anemia(raw):
    values = _numbers(raw, ANEMIA_FIELDS)
    age = values[0]
    if age <= 0 or age != int(age):
        raise ValueError("Age must be a positive whole number.")
    if any(v < 0 for v in values[1:]):
        raise ValueError("Medical values cannot be negative.")
    sex = _choice(raw, "sex", ("Male", "Female"), "Please select Male or Female.")
    return pd.DataFrame([{
        "Age": age, "Sex": sex, "RBC": values[1], "PCV": values[2], "MCV": values[3],
        "MCH": values[4], "MCHC": values[5], "RDW": values[6], "TLC": values[7],
        "PLT /mm3": values[8], "HGB": values[9],
    }])


def report_to_form(module, extracted):
    """Map report-reader field names onto the manual-form field names."""
    data = dict(extracted)
    if module == "diabetes" and "age" in data:
        data["Age"] = data.pop("age")
    elif module == "heart" and "heart_age" in data:
        data["age"] = data.pop("heart_age")
    elif module == "liver" and "sex" in data:
        data["gender"] = data.pop("sex")
    return data
