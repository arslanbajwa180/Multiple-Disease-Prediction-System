"""Application configuration.

Secrets and environment-specific settings are read from environment
variables so they never need to be hard-coded in source control.
"""
import os
import secrets

# DF-05: the session secret must come from the environment.
# If it is not set, a random key is generated for this run only
# (sessions will then be invalidated when the server restarts).
SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)

# DF-06: debug mode is OFF unless explicitly enabled for local development.
DEBUG = os.environ.get("FLASK_DEBUG", "0") == "1"

# Harden the session cookie.
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = os.environ.get("SESSION_COOKIE_SECURE", "0") == "1"

# Login sessions last this many days (cookie kept after the browser closes).
from datetime import timedelta
PERMANENT_SESSION_LIFETIME = timedelta(days=int(os.environ.get("SESSION_DAYS", "7")))
