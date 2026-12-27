"""Test fixtures.

If TensorFlow or PyMuPDF are not installed (e.g. on a CI machine), light
stubs are inserted so the rest of the application can still be tested;
tests that need the real libraries are skipped automatically.
"""
import shutil
import sys
import types
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

try:
    import tensorflow  # noqa: F401
    HAS_TF = True
except ImportError:
    HAS_TF = False
    tf = types.ModuleType("tensorflow")
    tf.keras = types.SimpleNamespace(models=types.SimpleNamespace(load_model=lambda path: None))
    sys.modules["tensorflow"] = tf

try:
    import fitz  # noqa: F401
    HAS_FITZ = True
except ImportError:
    HAS_FITZ = False
    sys.modules["fitz"] = types.ModuleType("fitz")

HAS_TESSERACT = shutil.which("tesseract") is not None or Path(r"C:\Program Files\Tesseract-OCR\tesseract.exe").exists()

import app as app_module  # noqa: E402


@pytest.fixture()
def app_mod(tmp_path, monkeypatch):
    monkeypatch.setattr(app_module, "DATABASE_PATH", tmp_path / "test_users.db")
    app_module.init_db()
    app_module.app.config["TESTING"] = True
    return app_module


@pytest.fixture()
def client(app_mod):
    return app_mod.app.test_client()


def make_report_png(lines, path):
    from PIL import Image, ImageDraw, ImageFont
    try:
        font = ImageFont.truetype("DejaVuSans.ttf", 30)
    except OSError:
        try:
            font = ImageFont.truetype("arial.ttf", 30)
        except OSError:
            font = ImageFont.load_default()
    image = Image.new("RGB", (1100, 90 + 46 * len(lines)), "white")
    draw = ImageDraw.Draw(image)
    draw.text((40, 25), "CITY DIAGNOSTIC LAB - TEST REPORT", fill="black", font=font)
    for i, line in enumerate(lines):
        draw.text((40, 85 + 46 * i), line, fill="black", font=font)
    image.save(path)
    return path
