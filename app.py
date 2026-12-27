from functools import wraps
from pathlib import Path
import sqlite3
import tempfile

from flask import Flask, render_template, request, session, redirect, url_for, flash, g
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
import joblib
import numpy as np
import tensorflow as tf
from PIL import Image

import config
from utils.report_reader import ALLOWED_EXTENSIONS, MAX_FILE_BYTES, extract_text, extract_values, MODULE_FIELDS
from utils.validation import (validate_diabetes, validate_heart, validate_liver,
                              validate_anemia, report_to_form)
from utils.recommendations import get_recommendations

app = Flask(__name__)
app.config.from_object(config)          # DF-05 / DF-06: secret key and debug from environment
app.config["MAX_CONTENT_LENGTH"] = MAX_FILE_BYTES

PROJECT_ROOT = Path(__file__).resolve().parent
DATABASE_PATH = PROJECT_ROOT / "users.db"

DIABETES_MODEL_PATH = PROJECT_ROOT / "models" / "diabetes_model.pkl"
HEART_MODEL_PATH = PROJECT_ROOT / "models" / "heart_model.pkl"
LIVER_MODEL_PATH = PROJECT_ROOT / "models" / "liver_model.pkl"
ANEMIA_MODEL_PATH = PROJECT_ROOT / "models" / "anemia_model.pkl"
PNEUMONIA_MODEL_PATH = PROJECT_ROOT / "models" / "pneumonia_model.keras"

diabetes_model = joblib.load(DIABETES_MODEL_PATH)
heart_model = joblib.load(HEART_MODEL_PATH)
liver_model = joblib.load(LIVER_MODEL_PATH)
anemia_model = joblib.load(ANEMIA_MODEL_PATH)
pneumonia_model = tf.keras.models.load_model(PNEUMONIA_MODEL_PATH)

# One entry per tabular module: validator + model + result labels.
TABULAR = {
    "diabetes": dict(validate=validate_diabetes, model=diabetes_model,
                     labels=("Lower diabetes risk predicted", "Higher diabetes risk predicted")),
    "heart": dict(validate=validate_heart, model=heart_model,
                  labels=("Lower heart disease risk predicted", "Higher heart disease risk predicted")),
    "liver": dict(validate=validate_liver, model=liver_model,
                  labels=("Lower liver disease risk predicted", "Higher liver disease risk predicted")),
    "anemia": dict(validate=validate_anemia, model=anemia_model, labels=None),
}


# ---------------------------------------------------------------- database
def get_db_connection():
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def init_db():
    connection = get_db_connection()
    connection.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL UNIQUE,
            password_hash TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    # DF-09: predictions are stored in the same database the app uses.
    connection.execute("""
        CREATE TABLE IF NOT EXISTS predictions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            disease TEXT NOT NULL,
            result TEXT NOT NULL,
            confidence REAL,
            recommendation TEXT,
            source TEXT NOT NULL DEFAULT 'form',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    connection.commit()
    connection.close()


init_db()


def save_prediction(disease, result, confidence, recommendation, source="form"):
    """Store a prediction for the logged-in user (guests are not tracked)."""
    if g.get("user") is None:
        return
    user_id = g.user["id"]
    connection = get_db_connection()
    try:
        connection.execute(
            """INSERT INTO predictions (user_id, disease, result, confidence, recommendation, source)
               VALUES (?, ?, ?, ?, ?, ?)""",
            (user_id, disease, str(result), confidence, recommendation, source))
        connection.commit()
    finally:
        connection.close()


def login_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        if g.user is None:
            flash("Please log in to view that page.", "info")
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapped


@app.before_request
def load_logged_in_user():
    """Runs before every request: turn the session's user_id into g.user.

    If the account no longer exists (e.g. deleted from the database), the stale
    session is cleared so the user is treated as a guest.
    """
    g.user = None
    if request.endpoint == "static":              # no database lookup for CSS files
        return
    user_id = session.get("user_id")
    if user_id is None:
        return
    connection = get_db_connection()
    try:
        g.user = connection.execute("SELECT id, name, email FROM users WHERE id = ?", (user_id,)).fetchone()
    finally:
        connection.close()
    if g.user is None:
        session.clear()


@app.context_processor
def inject_current_user():
    """Make the logged-in user available to every template as current_user."""
    return {"current_user": g.get("user")}


def is_safe_next(target):
    """Only allow redirects to paths on this site (prevents open redirects)."""
    return bool(target) and target.startswith("/") and not target.startswith("//") and "\\" not in target


# ---------------------------------------------------------------- prediction helpers
def predict_tabular(module, model_input):
    model = TABULAR[module]["model"]
    rows = model_input if module in ("liver", "anemia") else [model_input]
    raw_prediction = model.predict(rows)[0]
    prediction = str(raw_prediction) if module == "anemia" else int(raw_prediction)
    confidence = round(float(max(model.predict_proba(rows)[0])) * 100, 2)
    return prediction, confidence


def screening_view(module, template):
    """Shared GET/POST handler for the four tabular screening pages."""
    prediction = confidence = error = None
    recommendations = None
    if request.method == "POST":
        try:
            model_input = TABULAR[module]["validate"](request.form)
            prediction, confidence = predict_tabular(module, model_input)
            recommendations = get_recommendations(module, prediction)
            save_prediction(module, prediction, confidence, recommendations[0])
        except ValueError as e:
            error = str(e)
        except KeyError:
            error = "Please fill in all fields."
    return render_template(template, prediction=prediction, confidence=confidence,
                           error=error, recommendations=recommendations)


# ---------------------------------------------------------------- pages
@app.route("/")
def home():
    return render_template("index.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if g.user is not None:                       # already logged in
        return redirect(url_for("home"))
    error = None
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not name or not email or not password:
            error = "Please fill in all fields."
        elif len(password) < 8:
            error = "Password must be at least 8 characters."
        else:
            connection = get_db_connection()
            try:
                connection.execute(
                    "INSERT INTO users (name, email, password_hash) VALUES (?, ?, ?)",
                    (name, email, generate_password_hash(password)))
                connection.commit()
            except sqlite3.IntegrityError:
                error = "An account with this email already exists."
            else:
                flash("Account created successfully. Please log in.", "success")
                return redirect(url_for("login"))
            finally:
                connection.close()
    return render_template("signup.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    if g.user is not None:                       # already logged in
        return redirect(url_for("home"))
    error = None
    # "next" arrives in the query string (GET) and is carried in a hidden form field (POST)
    next_page = request.form.get("next") or request.args.get("next", "")
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        if not email or not password:
            error = "Please enter your email and password."
        else:
            connection = get_db_connection()
            try:
                user = connection.execute("SELECT * FROM users WHERE email = ?", (email,)).fetchone()
            finally:
                connection.close()
            if user and check_password_hash(user["password_hash"], password):
                session.clear()                  # drop any old session data
                session.permanent = True         # keep login for PERMANENT_SESSION_LIFETIME
                session["user_id"] = user["id"]
                session["user_name"] = user["name"]
                flash(f"Welcome back, {user['name']}! You are now logged in.", "success")
                if is_safe_next(next_page):
                    return redirect(next_page)
                return redirect(url_for("home"))
            error = "Invalid email or password."
    return render_template("login.html", error=error, next_page=next_page if is_safe_next(next_page) else "")


@app.route("/logout")
def logout():
    """DF-10: end the session."""
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("home"))


@app.route("/history")
@login_required
def history():
    """DF-09: show the logged-in user's previous predictions."""
    connection = get_db_connection()
    try:
        rows = connection.execute(
            """SELECT disease, result, confidence, recommendation, source, created_at
               FROM predictions WHERE user_id = ? ORDER BY id DESC""",
            (g.user["id"],)).fetchall()
    finally:
        connection.close()
    return render_template("history.html", rows=rows)


@app.route("/diabetes", methods=["GET", "POST"])
def diabetes():
    return screening_view("diabetes", "diabetes.html")


@app.route("/heart", methods=["GET", "POST"])
def heart():
    return screening_view("heart", "heart.html")


@app.route("/liver", methods=["GET", "POST"])
def liver():
    return screening_view("liver", "liver.html")


@app.route("/anemia", methods=["GET", "POST"])
def anemia():
    return screening_view("anemia", "anemia.html")


@app.route("/upload-report/<module>", methods=["POST"])
def upload_report(module):
    """Extract report values and predict only when every model input is available."""
    if module not in MODULE_FIELDS:
        return "Unknown report module", 404

    def page(status=200, **kw):
        context = dict(extracted=None, missing=None, message=None, error=None, prediction=None,
                       confidence=None, prediction_label=None, recommendations=None)
        context.update(kw)
        return render_template("report_result.html", module=module.title(), **context), status

    file = request.files.get("report_file")
    if not file or not file.filename:
        return page(400, error="Please choose a JPG, PNG, or PDF report.")

    original_name = secure_filename(file.filename)
    extension = Path(original_name).suffix.lower().lstrip(".")
    if extension not in ALLOWED_EXTENSIONS:
        return page(400, error="Unsupported file type. Upload JPG, PNG, or PDF only.")

    data = file.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        return page(400, error="File is too large. Maximum size is 15 MB.")
    if not data:
        return page(400, error="The selected file is empty.")

    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix="." + extension) as temp:
            temp.write(data)
            temp_path = Path(temp.name)
        extracted_text = extract_text(temp_path)
        if not extracted_text.strip():
            raise ValueError("No readable text was found. Try a clearer image or a text-based PDF.")
        extracted = extract_values(extracted_text, module)
    except Exception as exc:
        message = str(exc)
        if "tesseract" in message.lower() or "tesseractnotfound" in type(exc).__name__.lower():
            message = ("OCR is not ready. Install the Tesseract OCR application and make sure it is "
                       "on PATH (or set the TESSERACT_CMD environment variable), then restart the app.")
        elif not isinstance(exc, ValueError):
            message = "Could not read this report. Check the file and OCR setup, then try again. Details: " + message[:180]
        return page(400, error=message)
    finally:
        if temp_path and temp_path.exists():
            temp_path.unlink(missing_ok=True)

    missing = [field for field in MODULE_FIELDS[module] if field not in extracted]
    if missing:
        return page(extracted=extracted, missing=missing,
                    message=("Some required values were not confidently detected. Please enter the missing "
                             "values manually in the existing form; the system will not guess them."))

    # DF-03: report values go through exactly the same validation as the manual form.
    try:
        model_input = TABULAR[module]["validate"](report_to_form(module, extracted))
    except (ValueError, KeyError) as exc:
        reason = str(exc) if isinstance(exc, ValueError) else "A required value is missing."
        return page(extracted=extracted, missing=[],
                    error=("The values read from the report did not pass validation: " + reason +
                           " Please check them against your report and use the manual form."))

    prediction, confidence = predict_tabular(module, model_input)
    labels = TABULAR[module]["labels"]
    prediction_label = labels[prediction] if labels else prediction
    recommendations = get_recommendations(module, prediction)
    save_prediction(module, prediction, confidence, recommendations[0], source="report")
    return page(extracted=extracted, missing=[], prediction=prediction, confidence=confidence,
                prediction_label=prediction_label, recommendations=recommendations)


@app.route("/pneumonia", methods=["GET", "POST"])
def pneumonia():
    prediction = confidence = error = recommendations = None
    if request.method == "POST":
        uploaded_file = request.files.get("xray")
        if not uploaded_file or not uploaded_file.filename:
            error = "Please select a chest X-ray image."
        else:
            try:
                image = Image.open(uploaded_file.stream).convert("RGB").resize((224, 224))
                image_array = np.expand_dims(np.array(image, dtype=np.float32), axis=0)
                # class 0 = NORMAL, class 1 = PNEUMONIA
                probability = float(np.asarray(pneumonia_model.predict(image_array, verbose=0)).reshape(-1)[0])
                if probability >= 0.5:
                    prediction, confidence = "PNEUMONIA", round(probability * 100, 2)
                else:
                    prediction, confidence = "NORMAL", round((1 - probability) * 100, 2)
                recommendations = get_recommendations("pneumonia", prediction)
                save_prediction("pneumonia", prediction, confidence, recommendations[0], source="x-ray")
            except Exception:
                error = "Could not process this image. Please upload a valid chest X-ray image."
    return render_template("pneumonia.html", prediction=prediction, confidence=confidence,
                           error=error, recommendations=recommendations)


@app.route("/directory")
def directory():
    return render_template("directory.html")


if __name__ == "__main__":
    # DF-06: debug is controlled by FLASK_DEBUG (off by default).
    app.run(debug=app.config["DEBUG"])
