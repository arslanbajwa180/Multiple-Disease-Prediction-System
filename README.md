# Multiple Disease Prediction System (AI Health)

An AI-based web application that screens for **diabetes, heart disease, liver disease,
anemia** (from clinical values or an uploaded lab report) and **pneumonia** (from a chest
X-ray). Every result shows the model confidence, health recommendations and a
non-diagnostic disclaimer. Logged-in users get a saved prediction history.

> This tool is a screening aid for education and awareness. It is **not** a medical diagnosis.

## Setup

1. Install Python 3.10+ (Anaconda/Conda recommended).
2. Install **Tesseract OCR** (needed for report upload from images/scanned PDFs).
   The app finds it automatically on PATH, in `C:\Program Files\Tesseract-OCR\`,
   or at the path in the `TESSERACT_CMD` environment variable.
3. Install the Python libraries:

   ```bash
   pip install -r requirements.txt
   ```

4. Set a secret key (see `.env.example`):

   ```bash
   # Windows (PowerShell)
   $env:SECRET_KEY = "a-long-random-string"
   # Linux / macOS
   export SECRET_KEY="a-long-random-string"
   ```

   Without it a random key is generated on every start (users are logged out on restart).
   Logins last `SESSION_DAYS` days (default 7). After logging in, users are taken to the home page
   (or back to the page they were trying to open, such as My History).
   Set `FLASK_DEBUG=1` only for local development.

## Run

```bash
python app.py
```

Open http://127.0.0.1:5000.

## Retrain models

```bash
python utils/prepare_heart_data.py      # once, before training the heart model
python utils/train_model.py             # diabetes
python utils/train_heart_model.py
python utils/train_liver_model.py
python utils/train_anemia_model.py
python utils/train_pneumonia_model.py   # needs datasets/pneumonia/chest_xray/{train,test}
```

Restart the app after retraining.

## Tests

```bash
python -m pytest -v tests
```

Tests that need TensorFlow, PyMuPDF, Tesseract or the chest X-ray images are skipped
automatically if those are not available.

## Project structure

```
app.py                  Flask routes, prediction, history, login/logout
config.py               secret key, debug and cookie settings from environment
utils/validation.py     shared validation for form and report inputs
utils/recommendations.py  precautions/recommendations per module and result
utils/report_reader.py  PDF text / OCR extraction and value parsing
utils/database.py       creates users and predictions tables in users.db
utils/train_*.py        training scripts;  utils/check_*.py  dataset inspection
templates/              HTML pages (incl. history.html, _recommendations.html)
tests/                  automated unit and integration tests
```
