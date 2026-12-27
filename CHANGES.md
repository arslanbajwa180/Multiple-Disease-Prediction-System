# Defect fixes (1 November 2026)

| ID | Defect | Fix | Files | Verified by |
|----|--------|-----|-------|-------------|
| DF-01 | "Hemoglobin (HGB): 9.6" style labels not read | Value pattern accepts one bracketed abbreviation/unit after the label; HGB alias no longer matches "Mean Corpuscular Hemoglobin" | utils/report_reader.py | UT-22, UT-23, IT-08 |
| DF-02 | Heart report FBS in mg/dL passed to model as-is | FBS converted to the 0/1 flag (1 if > 120 mg/dL) | utils/report_reader.py | UT-24 |
| DF-03 | Report values not validated like form values | Shared validators used by form and upload routes | utils/validation.py, app.py | UT-25 |
| DF-04 | Tesseract path hard-coded to Windows | TESSERACT_CMD env var -> PATH -> Windows default | utils/report_reader.py | UT-26 |
| DF-05 | Hard-coded SECRET_KEY | Read from SECRET_KEY env var, random fallback | config.py, app.py | UT-27 |
| DF-06 | debug=True | Debug only when FLASK_DEBUG=1 | config.py, app.py | UT-27 |
| DF-07 | Form cleared after submit | Inputs and selects re-filled from the submitted form | templates/*.html | IT-12 |
| DF-08 | Recommendations only for diabetes; no disclaimer on heart/liver | Recommendations + disclaimer for all five modules and report results | utils/recommendations.py, templates/_recommendations.html | IT-13 |
| DF-09 | Predictions never stored | predictions table in users.db; saved for logged-in users; /history page | app.py, templates/history.html, utils/database.py | IT-14, IT-15 |
| DF-10 | No logout; login not reflected in UI | /logout route; header shows History/Log out when logged in | app.py, templates/index.html, templates/login.html | IT-16 |
| DF-11 | Library versions not pinned | requirements.txt (scikit-learn==1.9.0) | requirements.txt | — |

Also added: README.md, .env.example and an automated test suite (tests/, run with `python -m pytest -v tests`).

# Login and session fixes (1 November 2026, second pass)

Found by testing the login flow in a real browser:

| ID | Problem | Fix | Verified by |
|----|---------|-----|-------------|
| DF-12 | After login the user stayed on the login page | Successful login redirects to the home page with a "Welcome back" message | IT-17 |
| DF-13 | `?next=` was lost because the login form posted to plain `/login`, so users were never returned to the page they asked for | Hidden `next` field in the login form; only same-site paths accepted | IT-18, IT-19 |
| DF-14 | A logged-in user could open the login and sign-up forms again | Both redirect to the home page when already logged in | IT-20 |
| DF-15 | Screening pages did not show who is logged in | "Logged in as … · My History · Log out" bar on every screening page and the directory | IT-21 |
| DF-16 | Session ended when the browser closed; a deleted account kept a valid-looking session | Permanent session (SESSION_DAYS, default 7); `before_request` loads the user from the database and clears stale sessions | IT-21, IT-22 |
| DF-17 | After sign-up the user stayed on the sign-up page | Redirect to the login page with "Account created successfully. Please log in." | IT-23 |

New files: templates/_flash.html (messages), templates/_userbar.html (login status bar).
