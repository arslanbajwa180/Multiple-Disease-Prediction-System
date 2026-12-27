"""Read text and common lab values from JPG, PNG and PDF medical reports.

OCR requires the Tesseract executable to be installed separately.
"""
import os
import re
import shutil
from pathlib import Path

from PIL import Image, ImageOps, ImageEnhance, ImageFilter
import pytesseract
import fitz  # PyMuPDF

# DF-04: locate the Tesseract executable on any operating system.
# Priority: TESSERACT_CMD environment variable -> tesseract on PATH ->
# default Windows installation folder.
WINDOWS_TESSERACT = r"C:\Program Files\Tesseract-OCR\tesseract.exe"


def _find_tesseract():
    candidates = [os.environ.get("TESSERACT_CMD"), shutil.which("tesseract")]
    if os.name == "nt":
        candidates.append(WINDOWS_TESSERACT)
    for candidate in candidates:
        if candidate and Path(candidate).exists():
            return candidate
    return None


_tesseract = _find_tesseract()
if _tesseract:
    pytesseract.pytesseract.tesseract_cmd = _tesseract

ALLOWED_EXTENSIONS = {"jpg", "jpeg", "png", "pdf"}
MAX_FILE_BYTES = 15 * 1024 * 1024

# Canonical field -> common labels printed on lab reports.
ALIASES = {
    "age": [r"\bage\b", r"patient age"],
    "sex": [r"\bsex\b", r"\bgender\b"],
    "Pregnancies": [r"\bpregnanc(?:y|ies)\b"],
    "Glucose": [r"\bfasting blood sugar\b", r"\bglucose\b", r"\bfbs\b"],
    "BloodPressure": [r"\bblood pressure\b", r"\btrestbps\b", r"\bdiastolic blood pressure\b"],
    "SkinThickness": [r"\bskin thickness\b", r"\bskinthickness\b"],
    "Insulin": [r"\binsulin\b"],
    "BMI": [r"\bbmi\b", r"body mass index"],
    "DiabetesPedigreeFunction": [r"\bdiabetes pedigree function\b", r"\bdpf\b"],
    "heart_age": [r"\bage\b"],
    "cp": [r"\bchest-pain type\b", r"\bchest pain\b", r"\bcp\b"],
    "trestbps": [r"\bresting blood pressure\b", r"\btrestbps\b"],
    "chol": [r"\btotal cholesterol\b", r"\bcholesterol\b", r"\bchol\b"],
    "fbs": [r"\bfasting blood sugar\b", r"\bfbs\b"],
    "restecg": [r"\bresting ecg\b", r"\brestecg\b"],
    "thalach": [r"\bmaximum heart rate\b", r"\bmax heart rate\b", r"\bthalach\b"],
    "exang": [r"\bexercise induced angina\b", r"\bexercise-induced angina\b", r"\bexang\b"],
    "oldpeak": [r"\boldpeak\b", r"st depression"],
    "slope": [r"\bslope\b"],
    "ca": [r"\bmajor vessels\b", r"\bnumber of vessels\b", r"\bca\b"],
    "thal": [r"\bthalassemia\b", r"\bthal\b"],
    "total_bilirubin": [r"\btotal bilirubin\b"],
    "direct_bilirubin": [r"\bdirect bilirubin\b"],
    "alkaline_phosphotase": [r"\balkaline phosphatase\b", r"\balkaline phosphotase\b", r"\balp\b"],
    "alt": [r"\balt\b", r"\bsgpt\b", r"alanine aminotransferase", r"alamine aminotransferase"],
    "ast": [r"\bast\b", r"\bsgot\b", r"aspartate aminotransferase"],
    "total_proteins": [r"\btotal proteins?\b", r"\btotal protein\b"],
    "albumin": [r"\balbumin\b"],
    "ag_ratio": [r"albumin\s+(?:and\s+)?globulin ratio", r"\ba/g ratio\b", r"\bag ratio\b"],
    "rbc": [r"\brbc\b", r"red blood cells?"],
    "pcv": [r"\bpcv\b", r"\bpacked cell volume\b", r"\bhematocrit\b", r"\bhct\b"],
    "mcv": [r"\bmcv\b", r"mean corpuscular volume"],
    "mch": [r"\bmch\b", r"mean corpuscular hemoglobin"],
    "mchc": [r"\bmchc\b", r"mean corpuscular hemoglobin concentration"],
    "rdw": [r"\brdw\b", r"red cell distribution width"],
    "tlc": [r"\btlc\b", r"total leukocyte count", r"white blood cell count", r"\bwbc\b"],
    "plt": [r"\bplatelet count\b", r"\bplatelets\b", r"\bplt\b"],
    # DF-01: do not let "Mean Corpuscular Hemoglobin (Concentration)" match HGB.
    "hgb": [r"\bhgb\b", r"\bhb\b", r"(?<!corpuscular )ha?emoglobin(?!\s+concentration)"],
}

MODULE_FIELDS = {
    "diabetes": ["Pregnancies", "Glucose", "BloodPressure", "SkinThickness", "Insulin", "BMI", "DiabetesPedigreeFunction", "age"],
    "heart": ["heart_age", "sex", "cp", "trestbps", "chol", "fbs", "restecg", "thalach", "exang", "oldpeak", "slope", "ca", "thal"],
    "liver": ["age", "sex", "total_bilirubin", "direct_bilirubin", "alkaline_phosphotase", "alt", "ast", "total_proteins", "albumin", "ag_ratio"],
    "anemia": ["age", "sex", "rbc", "pcv", "mcv", "mch", "mchc", "rdw", "tlc", "plt", "hgb"],
}



def _ocr_image(image):
    image = ImageOps.exif_transpose(image).convert("L")

    # Enlarge the image to improve text recognition.
    image = image.resize((image.width * 2, image.height * 2))

    image = ImageEnhance.Contrast(image).enhance(2.0)
    image = image.filter(ImageFilter.SHARPEN)

    return pytesseract.image_to_string(
        image,
        config="--oem 3 --psm 6"
    )



def extract_text(path):
    path = Path(path)
    if path.suffix.lower() == ".pdf":
        text_parts = []
        with fitz.open(path) as doc:
            if doc.page_count > 20:
                raise ValueError("PDF must have 20 pages or fewer.")
            for page in doc:
                page_text = page.get_text("text").strip()
                if page_text:
                    text_parts.append(page_text)
                else:
                    pix = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                    image = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                    text_parts.append(_ocr_image(image))
        return "\n".join(text_parts)
    with Image.open(path) as image:
        return _ocr_image(image)



def _parse_number(text, patterns):
    lines = [
        re.sub(r"\s+", " ", line).strip()
        for line in text.splitlines()
        if line.strip()
    ]

    for pattern in patterns:
        regex = re.compile(pattern, re.IGNORECASE)

        for i, line in enumerate(lines):
            match = regex.search(line)
            if not match:
                continue

            # Check the same line and the next two lines.
            # PDF tables often put labels and values on separate lines.
            candidates = [line[match.end():]]
            candidates.extend(lines[i + 1:i + 3])

            for candidate in candidates:
                # DF-01: allow one bracketed abbreviation or unit between the
                # label and the value, e.g. "Hemoglobin (HGB): 9.6" or
                # "Glucose (mg/dL): 148". A match that ends *inside* brackets
                # (e.g. "(HGB" followed by "): 9.6") is still rejected, so the
                # label outside the brackets is used instead.
                value_match = re.search(
                    r"^\s*(?:\([^()]*\)\s*)?[:=]?\s*(-?\d+(?:[.,]\d+)?)\b",
                    candidate
                )

                if value_match:
                    try:
                        return float(
                            value_match.group(1).replace(",", ".")
                        )
                    except ValueError:
                        continue

    return None


def extract_values(text, module):
    result = {}

    # Normalize common OCR/PDF whitespace.
    text = text.replace("\u00a0", " ")

    for field in MODULE_FIELDS[module]:
        if field == "sex":
            match = re.search(
                r"\b(?:sex|gender)(?:\s+code)?\b\s*[:=\-]?\s*(?:\n\s*)?(male|female|m|f|0|1)\b",
                text,
                re.IGNORECASE
            )

            if match:
                raw = match.group(1).lower()

                if module == "heart":
                    result[field] = (
                        1 if raw in ("male", "m", "1") else 0
                    )
                else:
                    result[field] = (
                        "Male" if raw in ("male", "m", "1") else "Female"
                    )

            continue

        alias_key = "age" if field == "heart_age" else field
        patterns = ALIASES.get(alias_key, [])

        value = _parse_number(text, patterns)

        if value is not None:
            # DF-02: the heart model expects fbs as a 0/1 flag
            # (1 = fasting blood sugar > 120 mg/dL). Reports print the
            # measured value, so convert it here.
            if module == "heart" and field == "fbs" and value not in (0, 1):
                value = 1.0 if value > 120 else 0.0
            result[field] = value

    return result

