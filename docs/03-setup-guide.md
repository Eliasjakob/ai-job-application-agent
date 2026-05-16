# Setup Guide

For workshop participants and self-paced learners.

> **Tip:** if you get stuck on a step, open Claude Code and paste the error. Claude Code can explain and fix most setup issues instantly.

---

## 0 · Prerequisites

| Tool | Required? | Quick check |
|---|---|---|
| Python ≥ 3.9 | yes | `python3 --version` |
| `pip` | yes | `pip --version` |
| Claude Code | yes | run `claude` in your terminal |
| A LinkedIn account | yes | (preferably a test account) |
| A Google account | optional (needed for Sheets logging) | |

---

## 1 · Get the code

Unzip `linkedin-easy-apply-agent-workshop.zip` somewhere convenient, then:

```bash
cd linkedin-easy-apply-agent-workshop/agent
```

---

## 2 · Install dependencies

```bash
python3 -m venv .venv
source .venv/bin/activate           # macOS / Linux
# (Windows: .venv\Scripts\activate)

pip install -r requirements.txt
playwright install chromium
```

If `pip install` is slow or fails, ask Claude Code:

> *Help me install the Python dependencies from `requirements.txt`. I'm on macOS / Windows / Linux.*

---

## 3 · Place your CV

Save your CV as a single PDF and drop it into the `cv/` folder, named exactly:

```
agent/cv/your_cv.pdf
```

Maximum file size: **2 MB**. If yours is larger, compress it (Claude Code can suggest tools).

---

## 4 · Pre-fill your profile

```bash
python parse_cv.py
```

The script reads your PDF and updates `profile.json` with whatever it could extract (email, phone, postal code, city, full name).

Now **open `profile.json`** and complete the rest manually:

- `salary_expectation` — e.g. `"70000"` (no currency symbol)
- `notice_period_months` — e.g. `"3"`
- `years_of_experience` — your total years
- `default_years_of_experience` — used for unknown skills (recommended: same value as `years_of_experience`)
- `language_de`, `language_en` — adjust to your level (defaults: native German, business English)
- `skills_known` — list of skill names (lowercase, single words preferred)
- `skills_years` — dictionary mapping skill → years of experience as string

If you don't know what to put, ask Claude Code:

> *Open `profile.json` and walk me through every field. Suggest values based on a typical Software Engineer with 5 years of experience.*

---

## 5 · Log in to LinkedIn (one time)

```bash
python login.py
```

A Chromium window opens. Log in manually (including 2FA if you have it). The script detects success automatically and saves `storageState.json`. You don't have to do this again — the session lasts weeks.

---

## 6 · Configure your search

Open `agent/config.py` and set:

```python
SEARCH_KEYWORDS = "Software Engineer"   # your role
SEARCH_LOCATION = "Berlin"              # your city
SEARCH_DISTANCE = 50                    # km radius
```

`DRY_RUN = True` should stay **True** for your first run.

---

## 7 · First dry run

```bash
python apply.py
```

A browser opens, runs your search, and walks through up to 2 jobs (`MAX_APPLICATIONS_PER_RUN`). For each, you'll see step-by-step logs like:

```
· autofill: 4 fields, 3 required — 4 filled, 0 no match
· visible buttons (enabled): ['Weiter zum Hauptinhalt', 'Start', 'Sie', …]
· Buttons: submit=False review=True next=True
· Review button clicked → next step (submit page).
✓ Submit button detected → DRY_RUN: dismissing modal without clicking.
→ dry_run:discarded
```

No application is submitted — every modal is closed before submit.

If something fails: check `docs/06-troubleshooting.md` or paste the error into Claude Code.

---

## 8 · (Optional) Google Sheets integration

If you want every submitted application logged to a Google Sheet:

1. Visit <https://console.cloud.google.com>. Create or pick a project.
2. **APIs & Services → Library** → enable **Google Sheets API** and **Google Drive API**.
3. **APIs & Services → Credentials → Create credentials → Service account**. Name it `linkedin-agent`, role `Editor`, done.
4. Click the service account → **Keys → Add key → Create new key → JSON**. Download.
5. Rename the file to `service_account.json` and place it inside `agent/`.
6. Open the JSON file and copy the `client_email` (looks like `linkedin-agent@…iam.gserviceaccount.com`).
7. Create a new Google Sheet. Click **Share** → paste the service-account email → **Editor**.
8. Copy the Sheet ID from the URL (the long string between `/d/` and `/edit`).
9. In `config.py`, set `SHEET_ID = "your_sheet_id_here"`.

Now every real submission will append a row to your sheet.

---

## 9 · Real submission

When the dry run is clean, edit `config.py`:

```python
DRY_RUN = False
MAX_APPLICATIONS_PER_RUN = 1          # start with 1!
```

Run `python apply.py` again. One real application will be submitted and (if Sheets is configured) a row will appear in your spreadsheet. After verifying, you can raise `MAX_APPLICATIONS_PER_RUN` — but **the rate limit caps you at 5 submissions per 60 minutes**.
