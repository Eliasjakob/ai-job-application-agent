# Troubleshooting

Common issues and how to fix them. Most can be solved by pasting the error into Claude Code with the prompt *"help me fix this error"*.

---

## Setup

### `playwright install chromium` is slow or times out

The download is ~150 MB. On slow networks it can take several minutes. Be patient; if it fails entirely:

```bash
HTTPS_PROXY=http://your-proxy:port playwright install chromium
```

### `pip install` fails on macOS with "compiler not found"

Install Xcode command-line tools:

```bash
xcode-select --install
```

### Python version too old

The agent requires Python ≥ 3.9. Check with `python3 --version`. On macOS use `brew install python@3.12`. On Linux use your package manager.

---

## Login

### `login.py` says "no login detected within 10 minutes"

The script polls for `linkedin.com/feed`, `/in/…`, `/jobs`, `/mynetwork`, `/messaging`, or `/notifications` in the URL. If LinkedIn redirected you elsewhere (security check, country splash), navigate manually to `/feed/` after logging in and the script will detect it.

### `storageState.json` is corrupted or session has expired

Delete it and re-run:

```bash
rm storageState.json
python login.py
```

---

## Dry run

### `→ skip:no_easy_apply` — agent skips every job

LinkedIn changed the Apply-button selector again. Update `EASY_APPLY_BTN` in `config.py`. Quick diagnostic:

> *Paste this into Claude Code:* "On a LinkedIn job page, what's the current HTML for the Apply button? Open https://linkedin.com/jobs/view/<some-id>/ and find the element."

### `→ error:no_progress` — agent loops then dismisses

The Loop Detector caught a non-progressing modal. A diagnostic screenshot was saved as `debug_no_progress_<timestamp>.png`. Open it; usually you'll see an unanswered radio-button group or a question the agent didn't recognize.

To fix:
1. Open the screenshot.
2. Identify the unanswered question type.
3. Add a new entry to `LABEL_TO_PROFILE_KEY` (in `config.py`) or extend `infer_answer` (in `apply.py`).
4. Use Claude Code:

> *In `config.py`, the agent failed to recognize a question labeled "<paste exact label>". Add the right mapping so it auto-fills next time.*

### `→ error:Locator.scroll_into_view_if_needed: Timeout`

The job page hadn't fully loaded when the agent tried to click. Solutions:
- Increase the post-`goto` wait in `apply_to_job` (currently 1500 ms)
- Re-run; the click retry usually resolves it on the second attempt

### Browser opens but the Apply button never appears

The job might no longer be "Easy Apply" or might have been removed. Check the URL manually in another browser.

---

## Filling fields

### Dropdown is filled with the wrong option ("Gar nicht" / "None" for German)

The brute-force fallback picked the first option because no language pattern matched. Make sure `profile.language_de_alternatives` includes the exact LinkedIn option label (e.g. `"Native or bilingual proficiency"`). When in doubt, look at the LinkedIn dropdown manually and copy the labels verbatim.

### Numeric field is filled with "5" but should be "0" or your actual skill years

The skill term wasn't recognized in `skills_years`. Either:
- Add the skill to `profile.skills_years` (token-based, e.g. `"sap fi": "0"`)
- Or lower the `default_years_of_experience` in `profile.json`

### Radio-button group isn't filled

Re-collect the field state and check the log:

> *Run `apply.py` again and tell me which radio groups it detected. Are the question labels correct?*

If a radio group isn't even detected, the question text might be far from the radio inputs in the DOM. Adjust `findQuestionText` in `apply.py` to walk further up the parent chain.

---

## Sheets

### `Sheets init failed: PermissionError`

The service-account email is **not yet shared** with the spreadsheet. Open the sheet → Share → paste the `client_email` from your `service_account.json` → set role to Editor → Save.

### `Sheets init failed: 403 (apiNotEnabled)`

You forgot to enable Google Sheets API and/or Google Drive API in the Google Cloud project. Both are required.

### Rows are appended in the wrong columns

The header row of your sheet doesn't match `SHEET_HEADERS` in `config.py`. Either rewrite the header in the sheet to match, or adjust `SHEET_HEADERS`.

---

## Anti-detection / rate-limit

### LinkedIn shows a security check / "Let's do a quick security check"

You've been flagged. Stop running the agent immediately. Wait at least 24 hours. Reduce `MAX_APPLICATIONS_PER_HOUR` (e.g. to 2). Consider the project compromised and use a different account.

### Agent runs too slowly even after my changes

The bottleneck is usually `is_visible(timeout=X)` calls across many elements. Use the **batched** JS collection in `_collect_visible_form_fields` rather than iterating in Python. See `apply.py` for the existing pattern.
