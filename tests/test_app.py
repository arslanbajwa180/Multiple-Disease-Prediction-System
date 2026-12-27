"""Automated unit and integration tests (Chapter 6 of the project report).

Run from the project folder with:   python -m pytest -v tests
"""
import io
import re
import sqlite3
from pathlib import Path

import pytest

from conftest import HAS_TF, HAS_FITZ, HAS_TESSERACT, make_report_png, ROOT
from utils.report_reader import _parse_number, extract_values, ALIASES, MODULE_FIELDS

D = dict(Pregnancies=6, Glucose=148, BloodPressure=72, SkinThickness=35, Insulin=0,
         BMI=33.6, DiabetesPedigreeFunction=0.627, Age=50)
H = dict(age=63, sex=1, cp=1, trestbps=145, chol=233, fbs=1, restecg=2, thalach=150,
         exang=0, oldpeak=2.3, slope=3, ca=0, thal=6)
L = dict(age=62, gender="Male", total_bilirubin=10.9, direct_bilirubin=5.5, alkaline_phosphotase=699,
         alt=64, ast=100, total_proteins=7.5, albumin=3.2, ag_ratio=0.74)
N = dict(age=28, sex="Female", rbc=5.66, pcv=34.0, mcv=60.1, mch=17.0, mchc=28.2, rdw=20.0,
         tlc=11.1, plt=128.3, hgb=9.6)
DIABETES_REPORT = ["Patient Age: 50", "Pregnancies: 6", "Glucose: 148 mg/dL", "Blood Pressure: 72 mmHg",
                   "Skin Thickness: 35 mm", "Insulin: 94 mu U/ml", "BMI: 33.6", "Diabetes Pedigree Function: 0.627"]
needs_ocr = pytest.mark.skipif(not HAS_TESSERACT, reason="Tesseract OCR not installed")


def text(response):
    return response.get_data(as_text=True)


def upload(client, module, path_or_bytes, name):
    data = open(path_or_bytes, "rb") if isinstance(path_or_bytes, (str, Path)) else io.BytesIO(path_or_bytes)
    return client.post(f"/upload-report/{module}", data={"report_file": (data, name)},
                        content_type="multipart/form-data")


def signup_login(client, email="ali@test.com", password="Secret123"):
    client.post("/signup", data=dict(name="Ali Raza", email=email, password=password))
    return client.post("/login", data=dict(email=email, password=password))


# ------------------------------------------------------------ unit tests
def test_UT01_parse_same_line():
    assert _parse_number("Glucose: 148 mg/dL", ALIASES["Glucose"]) == 148.0

def test_UT02_parse_next_line():
    assert _parse_number("Insulin\n85\nmu U/ml", ALIASES["Insulin"]) == 85.0

def test_UT03_parse_comma_decimal():
    assert _parse_number("Albumin : 3,3 g/dL", ALIASES["albumin"]) == 3.3

def test_UT04_sex_encoding():
    assert extract_values("Sex: Male", "heart")["sex"] == 1
    assert extract_values("Gender: F", "anemia")["sex"] == "Female"

def test_UT05_missing_not_guessed():
    found = extract_values("Age: 40\nGlucose: 120", "diabetes")
    missing = {f for f in MODULE_FIELDS["diabetes"] if f not in found}
    assert missing == {"Pregnancies", "BloodPressure", "SkinThickness", "Insulin", "BMI", "DiabetesPedigreeFunction"}

@pytest.mark.parametrize("tid,url,data,message", [
    ("UT06", "/diabetes", {**D, "Insulin": -5}, "cannot be negative"),
    ("UT07", "/diabetes", {**D, "Glucose": 0}, "must be greater than zero"),
    ("UT08", "/diabetes", {**D, "Pregnancies": 2.5}, "whole number"),
    ("UT09", "/heart", {**H, "cp": 5}, "between 1 and 4"),
    ("UT10", "/heart", {**H, "thal": 4}, "3, 6, or 7"),
    ("UT11", "/liver", {**L, "gender": "Other"}, "valid gender"),
    ("UT12", "/anemia", {**N, "age": 0}, "positive whole number"),
    ("UT13", "/heart", {k: v for k, v in H.items() if k != "chol"}, "fill in all fields"),
])
def test_UT06_13_form_validation(client, tid, url, data, message):
    assert message in text(client.post(url, data=data))

def test_UT14_short_password(client):
    assert "at least 8" in text(client.post("/signup", data=dict(name="A", email="a@x.com", password="short")))

def test_UT15_duplicate_email(client):
    client.post("/signup", data=dict(name="Ali Raza", email="ali@test.com", password="Secret123"))
    r = client.post("/signup", data=dict(name="Ali", email="ALI@test.com ", password="Secret123"))
    assert "already exists" in text(r)


def test_UT16_password_hashed(client, app_mod):
    signup_login(client)
    con = sqlite3.connect(app_mod.DATABASE_PATH)
    stored = con.execute("select password_hash from users where email='ali@test.com'").fetchone()[0]
    con.close()
    assert stored != "Secret123" and stored.startswith(("scrypt:", "pbkdf2:"))

def test_UT17_unsupported_type(client):
    r = upload(client, "diabetes", b"hello", "r.txt")
    assert r.status_code == 400 and "Unsupported file type" in text(r)

def test_UT18_empty_file(client):
    r = upload(client, "diabetes", b"", "r.png")
    assert r.status_code == 400 and "empty" in text(r)

def test_UT19_unknown_module(client):
    assert client.post("/upload-report/kidney").status_code == 404

def test_UT20_pneumonia_no_file(client):
    assert "Please select a chest X-ray" in text(client.post("/pneumonia", data={}))

def test_UT21_pneumonia_corrupt_image(client):
    r = client.post("/pneumonia", data={"xray": (io.BytesIO(b"notanimage"), "x.png")},
                    content_type="multipart/form-data")
    assert "Could not process this image" in text(r)

def test_UT22_hgb_label_order():
    a = extract_values("Hemoglobin: 9.6 g/dL\nMCH (Mean Corpuscular Hemoglobin): 17.0", "anemia")
    b = extract_values("MCH (Mean Corpuscular Hemoglobin): 17.0\nHemoglobin: 9.6 g/dL", "anemia")
    assert a["hgb"] == 9.6 and b["hgb"] == 9.6 and b["mch"] == 17.0

def test_UT23_bracketed_label():                                   # DF-01
    assert extract_values("Hemoglobin (HGB): 9.6 g/dL", "anemia").get("hgb") == 9.6
    assert extract_values("Glucose (mg/dL): 148", "diabetes").get("Glucose") == 148.0

def test_UT24_heart_fbs_conversion():                              # DF-02
    assert extract_values("Fasting Blood Sugar: 132 mg/dL", "heart")["fbs"] == 1.0
    assert extract_values("Fasting Blood Sugar: 98 mg/dL", "heart")["fbs"] == 0.0

def test_UT25_report_values_validated(client, monkeypatch):        # DF-03
    import app as app_module
    values = {"heart_age": 63, "sex": 1, "cp": 9, "trestbps": 145, "chol": 233, "fbs": 1, "restecg": 2,
              "thalach": 150, "exang": 0, "oldpeak": 2.3, "slope": 3, "ca": 0, "thal": 6}
    monkeypatch.setattr(app_module, "extract_text", lambda path: "dummy text")
    monkeypatch.setattr(app_module, "extract_values", lambda t, m: dict(values))
    t = text(upload(client, "heart", b"\x89PNG fake", "r.png"))
    assert "did not pass validation" in t and "between 1 and 4" in t and "Model prediction" not in t

def test_UT26_tesseract_lookup(monkeypatch):                       # DF-04
    import utils.report_reader as rr
    monkeypatch.setenv("TESSERACT_CMD", __file__)                  # any existing file
    assert rr._find_tesseract() == __file__

def test_UT27_secret_from_env(monkeypatch):                        # DF-05 / DF-06
    import importlib, config
    monkeypatch.setenv("SECRET_KEY", "from-environment")
    monkeypatch.delenv("FLASK_DEBUG", raising=False)
    importlib.reload(config)
    assert config.SECRET_KEY == "from-environment" and config.DEBUG is False
    monkeypatch.delenv("SECRET_KEY")
    importlib.reload(config)
    assert len(config.SECRET_KEY) == 64 and config.SECRET_KEY != "change-this-to-a-random-secret-key"

# ------------------------------------------------------------ integration tests
def test_IT01_signup_login_session(client):
    r = signup_login(client)
    assert r.status_code == 302 and r.headers["Location"].endswith("/")
    with client.session_transaction() as s:
        assert s.get("user_id") is not None


def test_IT02_diabetes_prediction(client):
    t = text(client.post("/diabetes", data=D))
    assert "Prediction: Positive" in t and "72.71" in t and "Health Recommendations" in t

def test_IT03_heart_prediction(client):
    t = text(client.post("/heart", data=H))
    assert "Lower Heart Disease Risk Predicted" in t and "59.66" in t

def test_IT04_liver_prediction(client):
    t = text(client.post("/liver", data=L))
    assert "Higher Liver Disease Risk Detected" in t and "95.74" in t

def test_IT05_anemia_prediction(client):
    t = text(client.post("/anemia", data=N))
    assert re.search(r"Model output:</strong>\s*Anemic", t) and "98.0" in t

@needs_ocr
def test_IT06_IT07_ocr_report_matches_manual(client, tmp_path):
    t_manual = text(client.post("/diabetes", data={**D, "Insulin": 94}))
    manual = re.search(r"Confidence:</strong> ([\d.]+)", t_manual).group(1)
    t = text(upload(client, "diabetes", make_report_png(DIABETES_REPORT, tmp_path / "d.png"), "d.png"))
    ocr = re.search(r"Model confidence: ([\d.]+)", t).group(1)
    assert "Higher diabetes risk predicted" in t and ocr == manual == "71.12"

@needs_ocr
def test_IT08_partial_report(client, tmp_path):
    p = make_report_png(["Age: 28", "Sex: Female", "Hemoglobin (HGB): 9.6 g/dL", "RBC: 5.66", "MCV: 60.1"], tmp_path / "a.png")
    t = text(upload(client, "anemia", p, "a.png"))
    assert "More information is required" in t and "Model prediction" not in t
    assert "<td>hgb</td>" in t                                   # read thanks to DF-01 fix

def test_IT09_ocr_misread_digit(client, monkeypatch):
    """OCR sometimes reads the digit 0 as the letter O; the field must be treated as missing."""
    import app as app_module
    ocr_text = "\n".join(l if not l.startswith("Insulin") else "Insulin: O" for l in DIABETES_REPORT)
    monkeypatch.setattr(app_module, "extract_text", lambda path: ocr_text)
    t = text(upload(client, "diabetes", b"\x89PNG fake", "z.png"))
    assert "Model prediction" not in t and "Fields not detected:</strong> Insulin" in t


@pytest.mark.skipif(not HAS_TF, reason="TensorFlow not installed")
def test_IT10_pneumonia_prediction(client):
    folder = ROOT / "datasets" / "pneumonia" / "chest_xray" / "test" / "PNEUMONIA"
    images = sorted(folder.glob("*.jpeg")) if folder.exists() else []
    if not images:
        pytest.skip("chest X-ray test images not present")
    r = client.post("/pneumonia", data={"xray": (open(images[0], "rb"), images[0].name)},
                    content_type="multipart/form-data")
    assert re.search(r"Model Prediction:</strong> (PNEUMONIA|NORMAL)", text(r))

@pytest.mark.skipif(not HAS_FITZ, reason="PyMuPDF not installed")
def test_IT11_text_pdf_report(client, tmp_path):
    import fitz
    doc = fitz.open(); page = doc.new_page()
    for i, line in enumerate(DIABETES_REPORT):
        page.insert_text((72, 72 + 18 * i), line, fontsize=11)
    path = tmp_path / "report.pdf"; doc.save(path)
    t = text(upload(client, "diabetes", path, "report.pdf"))
    assert "Higher diabetes risk predicted" in t and "71.12" in t

def test_IT12_form_values_retained(client):                       # DF-07
    t = text(client.post("/heart", data=H))
    assert 'name="chol" value="233"' in t and 'value="6" selected' in t

@pytest.mark.parametrize("url,data,title", [                       # DF-08
    ("/heart", H, "Healthy Lifestyle Tips"),
    ("/liver", L, "Health Recommendations"),
    ("/anemia", N, "Health Recommendations"),
])
def test_IT13_recommendations_all_modules(client, url, data, title):
    t = text(client.post(url, data=data))
    assert title in t and "not a confirmed medical diagnosis" in t

def test_IT14_history_saved(client, app_mod):                     # DF-09
    signup_login(client)
    client.post("/diabetes", data=D)
    client.post("/anemia", data=N)
    t = text(client.get("/history"))
    assert "Diabetes" in t and "Anemia" in t and "72.71%" in t and "02 RECORDS" in t

def test_IT15_guest_not_tracked_and_history_protected(client, app_mod):
    client.post("/diabetes", data=D)
    con = sqlite3.connect(app_mod.DATABASE_PATH)
    assert con.execute("select count(*) from predictions").fetchone()[0] == 0
    con.close()
    r = client.get("/history")
    assert r.status_code == 302 and "/login" in r.headers["Location"]

def test_IT16_logout(client):                                      # DF-10
    signup_login(client)
    assert "Log out" in text(client.get("/"))
    r = client.get("/logout", follow_redirects=True)
    with client.session_transaction() as s:
        assert "user_id" not in s
    t = text(r)
    assert "You have been logged out." in t and "Sign Up" in t


# ------------------------------------------------------------ login & session behaviour
def test_IT17_login_goes_home_with_welcome(client):
    client.post("/signup", data=dict(name="Ali Raza", email="ali@test.com", password="Secret123"))
    bad = client.post("/login", data=dict(email="ali@test.com", password="wrong"))
    assert bad.status_code == 200 and "Invalid email or password" in text(bad)
    r = client.post("/login", data=dict(email="ali@test.com", password="Secret123"), follow_redirects=True)
    t = text(r)
    assert r.request.path == "/" and "Welcome back, Ali Raza!" in t and "My History (Ali Raza)" in t

def test_IT18_login_returns_to_requested_page(client):
    client.post("/signup", data=dict(name="Ali Raza", email="ali@test.com", password="Secret123"))
    r = client.get("/history")
    assert r.status_code == 302 and "next=/history" in r.headers["Location"]
    form = text(client.get("/login?next=/history"))
    assert 'name="next" value="/history"' in form                 # carried through the POST
    r = client.post("/login", data=dict(email="ali@test.com", password="Secret123", next="/history"))
    assert r.status_code == 302 and r.headers["Location"].endswith("/history")

@pytest.mark.parametrize("target", ["//evil.example.com", "https://evil.example.com", "/\\evil.example.com"])
def test_IT19_open_redirect_blocked(client, target):
    client.post("/signup", data=dict(name="Ali Raza", email="ali@test.com", password="Secret123"))
    r = client.post("/login", data=dict(email="ali@test.com", password="Secret123", next=target))
    assert r.status_code == 302 and r.headers["Location"] in ("/", "http://localhost/")

def test_IT20_logged_in_user_skips_login_and_signup(client):
    signup_login(client)
    for url in ("/login", "/signup"):
        r = client.get(url)
        assert r.status_code == 302 and r.headers["Location"] in ("/", "http://localhost/")

def test_IT21_session_persists_across_pages(client):
    r = signup_login(client)
    cookie = r.headers.get("Set-Cookie", "")
    assert "Expires=" in cookie and "HttpOnly" in cookie            # permanent, HttpOnly session
    for url in ("/diabetes", "/heart", "/liver", "/anemia", "/pneumonia", "/directory"):
        assert "Logged in as <strong>Ali Raza</strong>" in text(client.get(url)), url
    client.get("/logout")
    assert "log in</a> to save your results" in text(client.get("/diabetes"))

def test_IT22_stale_session_cleared(client, app_mod):
    signup_login(client)
    con = sqlite3.connect(app_mod.DATABASE_PATH); con.execute("DELETE FROM users"); con.commit(); con.close()
    t = text(client.get("/"))
    assert "Sign Up" in t
    with client.session_transaction() as s:
        assert "user_id" not in s

def test_IT23_signup_redirects_to_login(client):
    r = client.post("/signup", data=dict(name="Ali Raza", email="ali@test.com", password="Secret123"), follow_redirects=True)
    assert r.request.path == "/login" and "Account created successfully. Please log in." in text(r)
