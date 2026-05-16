# Workshop Prompts — Build the LinkedIn Easy Apply Agent from Scratch

> **For the workshop organizer:** copy each `## Step N` section into one PowerPoint slide. The structure inside each step is identical, so once you've styled one slide you can reuse the template.
>
> **For participants:** open Claude Code in an empty folder. Paste each prompt **verbatim**. The first three steps use **Plan mode** — Claude will first show you _what_ it intends to do; you read the plan and accept it before code is written. From Step 4 on, Claude Code generates the code directly.

---

## How to read each slide

Every slide follows the same structure:

| Element | Meaning |
|---|---|
| **🎯 Goal** | What concrete file(s) or behavior you end up with |
| **💡 Why this matters** | The architectural lesson — what concept this step teaches |
| **▶️ How to run** | Whether to use Plan mode (`/plan`) or direct execution |
| **📋 Prompt** | The exact text to paste into Claude Code |
| **✅ Checkpoint** | How you verify the step worked |

---

## Step 0 — Setup (instructor-led, 5 min)

**🎯 Goal:** Empty workspace + Claude Code ready

**▶️ Instruction (do NOT paste into Claude Code):**

```bash
mkdir ~/linkedin-agent && cd ~/linkedin-agent
claude          # opens Claude Code in this empty folder
```

**✅ Checkpoint:** `pwd` shows `~/linkedin-agent`. Claude Code prompt is open.

---

## Step 1 — Project skeleton

**🎯 Goal:** Folder structure + `requirements.txt` + `.gitignore` + empty placeholder files

**💡 Why this matters:** Every agent needs a clear file layout. We separate **configuration** (`config.py`), **orchestration** (`apply.py`), **authentication** (`login.py`), **integrations** (`sheets.py`), and **data** (`profile.json`, `cv/`). This separation is the foundation of any maintainable agent.

**▶️ How to run:** Type `/plan` in Claude Code, press Enter, then paste the prompt below. Read the plan that Claude proposes; if it looks reasonable, accept it.

**📋 Prompt:**

```text
Build the project skeleton for a LinkedIn job-application agent. The agent will be written in Python and use Playwright to automate a real Chromium browser.

Create the following directory structure inside the current working directory:

linkedin-agent/
├── agent/
│   ├── config.py          (empty placeholder)
│   ├── apply.py           (empty placeholder)
│   ├── login.py           (empty placeholder)
│   ├── sheets.py          (empty placeholder)
│   ├── parse_cv.py        (empty placeholder)
│   ├── profile.json       (empty JSON object {})
│   ├── jobs.txt           (single comment line: "# One LinkedIn job URL per line")
│   ├── requirements.txt   (with: playwright>=1.48, gspread>=6.0, google-auth>=2.30, pypdf>=4.0)
│   ├── .gitignore         (excludes .venv/, __pycache__/, *.pyc, storageState.json, service_account.json, applications.log, profile.json, cv/*.pdf, debug_*.png)
│   └── cv/
│       └── README.md      ("Put your CV PDF here, named exactly your_cv.pdf")

Also create a top-level README.md with a 5-line description of what the agent does and a compliance disclaimer that LinkedIn's ToS prohibit automation.

Do not implement any logic yet — only the structure and starter files.
```

**✅ Checkpoint:** `ls -la agent/` shows all six Python files (empty), `profile.json`, `jobs.txt`, `requirements.txt`, `.gitignore`, and `cv/README.md`.

---

## Step 2 — Central configuration (`config.py`)

**🎯 Goal:** All knobs and selectors live in one file. Search params, behavior flags, CSS/aria selectors, label-to-profile-key mapping.

**💡 Why this matters:** Agents must be **configurable without code changes**. Anything brittle (selectors, URLs, thresholds) goes in `config.py`. When LinkedIn changes their HTML, you only patch `config.py`.

**▶️ How to run:** Type `/plan` in Claude Code, press Enter, then paste the prompt below.

**📋 Prompt:**

```text
Build agent/config.py — the central configuration for the LinkedIn Easy Apply agent.

It must export the following constants:

1. PATHS (built from `pathlib.Path(__file__).parent`):
   - CV_PATH = cv/your_cv.pdf
   - STORAGE_STATE = storageState.json
   - JOBS_FILE = jobs.txt
   - PROFILE_FILE = profile.json
   - LOG_FILE = applications.log
   - SERVICE_ACCOUNT_FILE = service_account.json

2. SEARCH CONFIG:
   - SEARCH_KEYWORDS = "Software Engineer"
   - SEARCH_LOCATION = "Berlin"
   - SEARCH_DISTANCE = 50
   - SEARCH_URL = "https://www.linkedin.com/jobs/search/?keywords={keywords}&location={location}&distance={distance}&f_AL=true"  (f_AL=true is LinkedIn's Easy Apply filter)

3. BEHAVIOR:
   - DRY_RUN = True
   - MAX_APPLICATIONS_PER_RUN = 2
   - MAX_APPLICATIONS_PER_HOUR = 5
   - HUMAN_DELAY_MS = (250, 700)
   - MAX_FORM_STEPS = 8
   - LOCALE = "de-DE"

4. GOOGLE SHEETS:
   - SHEET_ID = "PUT_YOUR_SHEET_ID_HERE"
   - SHEET_TAB = "Sheet1"
   - SHEET_HEADERS = list of 10 column names: Date, Time, Company, Job Title, Location, Job URL, Status, Phone, Salary Expectation, CV

5. SELECTORS for Playwright (note: LinkedIn renders the modal inside a Shadow DOM under #interop-outlet, but Playwright traverses open shadow DOMs transparently):
   - EASY_APPLY_BTN: combined selector that matches the Apply button — both <a aria-label="Mit LinkedIn ... bewerben"> and <button class="jobs-apply-button"> variants. Also support English "Easy Apply" / "Apply with LinkedIn".
   - MODAL_INDICATOR: ':text-matches("^Bewerben bei", "i"), :text-matches("^Apply to", "i")'
   - ALREADY_APPLIED_INDICATOR: spans with text "Bewerbung gesendet", "Beworben", "Applied"
   - NEXT_BTN: buttons containing "Weiter" or "Next" or with aria-label "Continue to next step"
   - REVIEW_BTN: buttons containing "Überprüfen" or "Review your application"
   - SUBMIT_BTN: buttons containing "Bewerbung senden" or "Submit application", including aria-label variants and data-control-name fallbacks
   - MODAL_CLOSE_BTN: buttons with aria-label "schließen" or "Dismiss"
   - DISCARD_CONFIRM_BTN: buttons containing "Verwerfen" or "Discard"
   - CV_UPLOAD_INPUT: 'input[type="file"]'
   - JOB_CARD_LINK: anchors with href containing /jobs/view/
   - JOB_TITLE_SEL, JOB_COMPANY_SEL, JOB_LOCATION_SEL: heuristic CSS selectors for the job header on the detail page
   - FOLLOW_CHECKBOX_LABEL: labels with text "Folgen Sie" or "Follow ... stay up to date"

6. LABEL_TO_PROFILE_KEY: a dict mapping common form-label substrings (lowercase, both German and English) to keys in profile.json. Cover: email, telefon/phone, landesvorwahl/country code, stadt/city, postleitzahl/postal code, land/country, gehalt/salary, kündigung/notice (months), arbeitserlaubnis/work authorization, berufserfahrung/experience, deutsch/german (language_de), englisch/english (language_en), umzug/relocate, remote, reisebereit/travel, führerschein/driver license, eintrittsdatum/start date, aktuell beschäftigt/currently employed.

7. DROPDOWN_KEYS: a set of profile keys whose values should be applied via <select>.select_option() (phone_country_label, work_authorization_de, language_de, language_en, willing_to_relocate, remote_work_ok, willing_to_travel, has_driver_license, currently_employed).

8. EMPTY_DROPDOWN_PLACEHOLDERS: tuple of lowercase strings that indicate a not-yet-selected select option: "option auswählen", "select an option", "wählen sie", "bitte auswählen".

Write the file with clear section headers as comments. Keep the German strings inside selectors verbatim — they target LinkedIn's German UI.
```

**✅ Checkpoint:** `python3 -c "import agent.config as C; print(C.SEARCH_URL)"` (after `cd` into the project root) prints the search URL template.

---

## Step 3 — One-time LinkedIn login (`login.py`)

**🎯 Goal:** Script that opens Chromium, lets the user log in manually, auto-detects success via URL polling, and saves the session to `storageState.json`.

**💡 Why this matters:** **Don't automate logins.** They trigger 2FA, captcha, and "unusual activity" flags. The agentic pattern is: **one-time human authentication → reusable session token**. We save the cookies+localStorage to `storageState.json` and re-use it for weeks.

**▶️ How to run:** Type `/plan` in Claude Code, press Enter, then paste the prompt below. **This is the last step that uses Plan mode** — from Step 4 onward, paste prompts directly without `/plan`.

**📋 Prompt:**

```text
Build agent/login.py — a one-time LinkedIn login script.

Requirements:
- Use playwright.sync_api.
- Import LOCALE and STORAGE_STATE from config.
- Launch Chromium with headless=False.
- Create a new browser context with the configured LOCALE.
- Navigate to https://www.linkedin.com/login.
- Print a clear message in English telling the user to log in manually (including 2FA if applicable). Mention that the session will save automatically as soon as a logged-in URL is detected. Timeout: 10 minutes.
- Use page.wait_for_url() with a regex that matches typical post-login paths: linkedin.com/(feed|in/|jobs|mynetwork|messaging|notifications). Timeout 600_000 ms.
- After detection, wait 2000 ms (so cookies finish setting), then save context.storage_state() to STORAGE_STATE.
- If timeout hits, print an error and exit cleanly.

Keep the file under 50 lines. Add a top-of-file docstring explaining the design choice (manual login → reusable session).
```

**✅ Checkpoint:** Run `python agent/login.py`. A browser opens, you log in manually, the script exits cleanly and `agent/storageState.json` exists (~10–20 KB).

---

## Step 4 — Personal profile + CV parser

**🎯 Goal:** `profile.json` template with all the keys the agent will look up, and a `parse_cv.py` script that pre-fills the basics from a PDF.

**💡 Why this matters:** The agent is **data-driven**. Its "brain" is `profile.json` — keys like `skills_years` map skills (from your CV) to years of experience. The pattern-inference layer in `apply.py` will query this map to answer "How many years of X?" questions.

**▶️ How to run:** Paste the prompt below directly into Claude Code (no Plan mode).

**📋 Prompt:**

```text
Two files for this step:

A) Replace agent/profile.json with a template that contains all the keys the agent will need:
   - Identity: first_name, last_name, full_name, email
   - Contact: phone (full E.164 like +491234567890), phone_country_label ("Deutschland (+49)"), phone_local (number without country code), address, city, postal_code, country
   - Job preferences: salary_expectation, notice_period_months, work_authorization_de ("Ja"), years_of_experience, default_years_of_experience
   - Languages: language_de ("Muttersprache oder zweisprachig"), language_de_alternatives (list including "Native or bilingual proficiency", "Native or Bilingual", "Native", "Fluent"), language_en ("Verhandlungssicher"), language_en_alternatives (list including "Full professional proficiency", "Professional working proficiency", "Fluent")
   - Flexibility: willing_to_relocate ("Ja"), remote_work_ok ("Ja"), willing_to_travel ("Ja"), has_driver_license ("Ja"), earliest_start_date ("Sofort"), earliest_start_date_en ("Immediately"), available_immediately ("Ja"), currently_employed ("Ja")
   - skills_known: list of lowercase skill names matching your CV (start with a generic list: agile, scrum, consulting, python, sql, excel, microsoft office, project management)
   - skills_years: dict mapping each skill to years of experience as a string

   Use placeholder values like "YOUR_FIRST_NAME" / "YOUR_LINKEDIN_EMAIL@example.com" for personal data. The participant will edit them.

B) Build agent/parse_cv.py — a CV parser:
   - Takes a PDF path (default: config.CV_PATH).
   - Uses pypdf to extract text.
   - Extracts via regex: email (standard regex), phone (+? digits with separators, length ≥ 9), postal code + city (German pattern "12345 City"), full name (heuristic: first non-empty line with letters and a space, length 4–60).
   - If phone starts with +49 or 0049, also derive phone_local (digits after the country code).
   - Loads existing profile.json, merges extracted fields, writes back.
   - Prints what was extracted and reminds the user to manually fill in salary, skills, language levels.

Run: python parse_cv.py    # uses default CV_PATH
     python parse_cv.py path/to/cv.pdf
```

**✅ Checkpoint:** `agent/profile.json` has all the keys listed above. `parse_cv.py` exists. (Real CV parsing happens later when participants drop their CV in.)

---

## Step 5 — The agent's main loop (`apply.py` part 1)

**🎯 Goal:** The skeleton of `apply.py` — orchestration only. Browser setup, job sourcing (jobs.txt OR LinkedIn search), per-job loop, opening the Easy Apply modal, CV upload, rate-limit enforcement, logging.

**💡 Why this matters:** This is where the **perception → decision → action loop** lives. Read this code and you understand the agent's high-level behavior in one file. We'll add field-filling intelligence in the next step.

**▶️ How to run:** Paste the prompt below into Claude Code.

**📋 Prompt:**

```text
Build agent/apply.py — the main orchestration. This step covers everything EXCEPT field filling and multi-step navigation (those come in Steps 6 and 7).

Imports: json, random, re, sys, time, urllib.parse, datetime, timedelta, Path, Optional, Tuple, Locator, Page, TimeoutError as PWTimeout, sync_playwright. Import config as C and SheetsClient from sheets (sheets.py will be stubbed for now — use a placeholder class that does nothing).

Implement these helpers:
- human_pause(): time.sleep(random.uniform(*C.HUMAN_DELAY_MS) / 1000)
- log(msg): prints with ISO timestamp prefix AND appends the same line to C.LOG_FILE.
- load_profile(): reads profile.json into a dict
- load_job_urls_from_file(): reads jobs.txt, strips comments and blank lines, returns list[str]

Rate limit:
- count_recent_submissions(window_hours=1): parses C.LOG_FILE for lines matching pattern '\[(?P<ts>[0-9T:\-]+)\].*→ submitted\b'. Returns count of timestamps within the last `window_hours` hours.

Job sourcing:
- collect_job_urls_from_search(page, limit): builds the search URL using C.SEARCH_URL.format(...) with urllib.parse.quote on keywords and location, and getattr(C, 'SEARCH_DISTANCE', 25). Navigates there, waits 1500 ms, then scrolls 6–8 times collecting hrefs from C.JOB_CARD_LINK locator. Filter: only keep hrefs containing '/jobs/view/'. Deduplicate. Return up to `limit` URLs.
- extract_job_meta(page) -> dict with keys company/title/location: tries C.JOB_TITLE_SEL, C.JOB_COMPANY_SEL, C.JOB_LOCATION_SEL with short timeouts. Returns empty strings if not found.

Modal handling:
- is_modal_open(page, timeout_ms): polls every 100 ms for any of: page.get_by_text("Bewerben bei").first.is_visible(timeout=80), page.get_by_text("Apply to").first.is_visible(timeout=80), page.locator(SUBMIT_BTN).count() > 0, page.get_by_text("Kontaktinfo", exact=True).first.is_visible(timeout=80). Returns True as soon as ANY indicator hits.
- already_applied(page) -> bool: uses C.ALREADY_APPLIED_INDICATOR.
- open_easy_apply(page) -> bool: waits up to 5s for the Apply button. Tries up to 2 click attempts with 1200 ms gap. After each click, waits up to 7000 ms for the modal. Returns True on success. On failure, saves a diagnostic screenshot named "debug_modal_miss_<unix_ts>.png" and returns False.

CV upload:
- upload_cv_if_needed(page): finds C.CV_UPLOAD_INPUT, if present and CV file exists, calls set_input_files() with C.CV_PATH, logs "✓ CV uploaded: <filename>", sleeps 0.8s, returns True.

Discard:
- discard_application(page): clicks C.MODAL_CLOSE_BTN (the X button), then polls up to 3s for C.DISCARD_CONFIRM_BTN and clicks it.

apply_to_job(page, url, profile) -> Tuple[str, dict]:
  page.goto(url, wait_until="domcontentloaded", timeout=45000)
  page.wait_for_timeout(1500)
  meta = extract_job_meta(page)
  if already_applied(page): return "skip:already_applied", meta
  if not open_easy_apply(page): return "skip:no_easy_apply", meta
  # Multi-step loop and field filling: stub for now — just call discard_application and return ("dry_run:discarded", meta)
  discard_application(page)
  return "dry_run:discarded", meta

main():
  - Verifies C.STORAGE_STATE exists, else prints error and returns 1.
  - Loads profile, jobs.txt URLs, instantiates SheetsClient.
  - Logs rate-limit status.
  - Launches Chromium headless=False, new_context with storage_state=C.STORAGE_STATE and locale=C.LOCALE.
  - If jobs.txt has URLs, use those (up to MAX_APPLICATIONS_PER_RUN). Else call collect_job_urls_from_search.
  - For each URL: log "[i/N] url", call apply_to_job, log result. If status == "submitted", call sheets.append_application(...).
  - human_pause() between jobs.
  - Closes browser, returns 0.

Use English log messages throughout. Keep it under 400 lines for this step. The multi-step navigation comes in Step 7.

Also stub agent/sheets.py with: a SheetsClient class whose __init__ does nothing and whose append_application(**kwargs) prints a debug line. The real implementation comes in Step 8.
```

**✅ Checkpoint:** `python -m py_compile agent/apply.py agent/sheets.py` succeeds. Running `python agent/apply.py` opens Chromium, performs a search, opens the modal on each job, and immediately dismisses it. Log shows `→ dry_run:discarded`.

---

## Step 6 — CV-based answer inference

**🎯 Goal:** The function `infer_answer(question_text, profile)` that takes a form question and returns an answer based on the CV profile. Plus `label_to_key` for direct mappings.

**💡 Why this matters:** This is the **decision layer** of the agent. It uses regex patterns (no LLM) to recognize three question categories — *experience years*, *language proficiency*, *yes/no skill question* — and looks up answers in `profile.skills_years`, `profile.language_de`, etc. The token-based matching prevents false positives like `"land"` matching `"Deutschland"`.

**▶️ How to run:** Paste the prompt below into Claude Code.

**📋 Prompt:**

```text
Extend agent/apply.py with the CV-based answer-inference layer.

Add these helper functions/constants:

EXPERIENCE_QUESTION_PATTERNS — list of compiled regexes that capture the SKILL from common phrasings:
- German: "(?:wie\s+viele\s+)?jahre\s+(?:berufs|arbeits)?erfahrung[^?]*?(?:mit|in|im\s+bereich)\s*[:\s]\s*(.+?)[?*\s]*$"
- English: "years\s+of\s+(?:[\w\-]+\s+)?experience[^?]*?(?:with|in)\s+(.+?)[?*\s]*$"
- English alt: "years\s+of\s+(.+?)\s+experience\s+(?:do\s+you|currently)"
- English generic: "\bexperience\s+(?:with|in)\b[\s:]+(.+?)[?*\s]*$"
All with re.IGNORECASE.

LANGUAGE_QUESTION_PATTERNS — list of (regex, profile_key) tuples:
- German+English pattern with "beherrschen|sprechen|level|niveau|kenntnisse|skills|wie gut|how well" followed by "deutsch|german" → "language_de"
- Same with "englisch|english" → "language_en"

YES_NO_QUESTION_PATTERN — single regex capturing the SKILL from phrasings like "Bringst du Fachwissen in X mit?" / "Have you experience with X?":
r"(?:bringen|bringst|haben\s+sie|hast\s+du|do\s+you\s+have|kennen\s+sie|sind\s+sie|are\s+you)[^?]*?(?:fachwissen|expertise|kenntnisse|skills|erfahrung|experience|familiar|proficient|comfortable)[^?]*?(?:in|im|mit|with)\s+(.+?)[?*\s]*$"

Token helper:
_SKILL_TOKEN_RE = re.compile(r"[a-zäöüß0-9&+#.]+", re.IGNORECASE)
_tokens(s): returns set of lowercase tokens from s with len ≥ 2.

_lookup_skill_years(question_skill, profile) -> Optional[str]:
- Normalize input, lookup in profile["skills_years"].
- Exact match first.
- Else: TOKEN-BASED — for each known skill in skills_years, if all its tokens are a subset of the question's tokens, it matches. Pick the match with the most tokens (most specific).
- Return year as string or None.

_skill_in_known(question_skill, profile) -> bool: same token-based logic against profile["skills_known"].

infer_answer(question_text, profile) -> Optional[str|list[str]]:
1. Try EXPERIENCE_QUESTION_PATTERNS in order. On match: lookup the skill. If found → return years. If not → return profile["default_years_of_experience"] (fallback).
2. Try LANGUAGE_QUESTION_PATTERNS. On match: return [primary] + profile[key + "_alternatives"] as a list (this is consumed by _select_dropdown to try multiple synonyms).
3. Try YES_NO_QUESTION_PATTERN. On match: return "Yes" (defensive default; we believe the candidate has the skill if the CV mentions adjacent skills).
4. Return None.

label_to_key(label_text) -> Optional[str]: TOKEN-BASED matching against C.LABEL_TO_PROFILE_KEY. For each needle, only return the key if ALL tokens of the needle are a subset of the label's tokens. Pick the longest match.

Write three small inline tests as comments showing expected outputs for:
- "Wie viele Jahre Erfahrung haben Sie mit: Agile Softwareentwicklung?" → "5" if "agile" in profile.skills_years
- "What is your level of proficiency in German?" → ["Muttersprache oder zweisprachig", "Native or bilingual proficiency", ...]
- "Are you familiar with Kubernetes?" → None (skill not in CV → Yes/No pattern returns Yes for known skills only). Wait — re-read the spec: defensive default is "Yes". So this test should return "Yes". Document this honestly.
```

**✅ Checkpoint:** Add a temporary `if __name__ == "__main__":` block, instantiate a sample profile dict, and call `infer_answer("How many years of experience with Python?", profile)` — prints the years from `skills_years["python"]`.

---

## Step 7 — Field collection + multi-step navigation

**🎯 Goal:** Complete the agent. Form-field collection via Shadow-DOM-aware JS, autofill, brute-force fallback, radio-button support, navigation (Next / Review / Submit), loop detection.

**💡 Why this matters:** This is **the part that makes the agent robust**. The single-JS-call form collection (one Browser roundtrip for all labels + inputs + radio groups) is what makes it fast. The brute-force fallback ensures we never get stuck on an unknown required field. The loop detector kills any non-progressing modal after 2 identical iterations.

**▶️ How to run:** Paste the prompt below into Claude Code. **This is the biggest prompt — Claude Code will write several hundred lines.**

**📋 Prompt:**

```text
Complete agent/apply.py with the field-collection, autofill, brute-force, and multi-step navigation layers.

1. _COLLECT_FIELDS_JS — a single JavaScript expression (string) that Playwright will run inside page.evaluate(). It must:
   - Define an inner generator deepAll(root, selector) that yields elements matching `selector` AND recursively into every open shadowRoot.
   - Define deepGetById(id) using the same recursive search.
   - Define isVisible(el): rect non-zero AND computed style display != none AND visibility != hidden AND opacity != "0".
   - Define findLabelForId(id): use deepAll to find label[for=<escaped id>].
   - Define findQuestionText(el): walks UP the DOM (up to 7 hops). Per level checks previousElementSibling for innerText ending with "?" / "?*" / "*". Also checks fieldset > legend for the closest fieldset ancestor.
   - Iterate all label elements (deepAll). For each visible label with text and 'for' attribute, find the input. Skip type=radio (handled separately below). Build a record: {text, id, tag, type, value, required (true if input.required OR aria-required OR label ends with *), selectedText (for selects: text of options[selectedIndex])}.
   - Iterate input[type="radio"] (deepAll). Group by .name. For each group: derive a question via findQuestionText(firstRadio), check required across all inputs in the group, build a record: {text: question, id: firstRadioId, tag: "radio_group", type: "radio", value: labelText of any checked option, required, selectedText: "", radios: [{id, value, labelText, checked}, ...]}.
   - For radio visibility check the LABEL (not the input, because LinkedIn marks radios as visually-hidden).
   - Return the combined list.

2. _collect_visible_form_fields(page) -> list: calls page.evaluate(_COLLECT_FIELDS_JS). Returns [] on error.

3. _is_select_unfilled_state(field) -> bool: True if tag=="select" AND selectedText is empty OR matches C.EMPTY_DROPDOWN_PLACEHOLDERS.

4. Dropdown helpers:
   - _RANGE_RE = r"(\d+)\s*[-–—to]+\s*(\d+)"
   - _PLUS_RE  = r"(\d+)\s*\+"
   - _SINGLE_NUM_RE = r"^\s*(\d+)\s*$"
   - _try_select_numeric_range(target, target_num): for option text matching a range "0-2", "3-5", picks the range containing target_num. For "5+", picks if target_num >= 5. Returns True on success.
   - _select_dropdown(target, value): value may be str or list[str]. Tries select_option(label=v, timeout=1000) for each candidate. If all fail, substring-matches each candidate against option texts. If still nothing, tries numeric-range matching. Raises RuntimeError if nothing fits.

5. Radio helpers:
   - _check_radio_group(page, field, value) -> bool: tries to match `value` against radio labelTexts (exact, substring), else defaults to "Ja"/"Yes" preference, else first radio. Calls _click_radio.
   - _click_radio(page, radio_id) -> bool: clicks the LABEL (label[for=...]) — radio inputs are visually-hidden. Falls back to check(force=True).

6. autofill_known_fields(page, profile) -> (n_total, n_required, n_filled, n_no_match):
   - Calls _collect_visible_form_fields.
   - For each field: clean_text = strip trailing * and ?.
   - Order: 1) infer_answer(clean_text, profile); 2) label_to_key(clean_text) → profile[key] if key in profile (mark force_dropdown if key in C.DROPDOWN_KEYS).
   - If value is None, count as no_match and continue.
   - Apply:
     * radio_group → _check_radio_group(page, f, value)
     * select or force_dropdown → if _is_select_unfilled_state(f): _select_dropdown(target, value)
     * else (input/textarea) → target.fill(value) only if current value is empty
   - Return tuple of counts.

7. _count_unfilled_required(page) -> int: count required fields where value is empty OR (tag=="select" AND _is_select_unfilled_state) OR (tag=="radio_group" AND no radio checked).

8. has_unfilled_required(page) -> bool: True if _count_unfilled_required > 0 OR any [role="alert"] is visible.

9. brute_force_fill_required(page, profile, aggressive=False) -> int (count filled):
   - For each field (or each required field if !aggressive):
     * Already filled → skip.
     * radio_group → click "Ja"/"Yes" via _check_radio_group.
     * select → try select "Yes" then "Ja", else if language question (text contains deutsch/german/englisch/english/sprache/language) pick LAST real option, else pick FIRST real option (skipping placeholders).
     * input → fill with default_years_of_experience (default "5").
   - Log each brute-fill action.

10. uncheck_follow_company(page): find C.FOLLOW_CHECKBOX_LABEL. Get its `for` attribute. Read checkbox state via el.evaluate("el => el.checked") (NOT via is_checked() — it has a 30s default timeout). If checked: click the label (not the input — input is visually-hidden).

11. click_first_visible(page, selector) -> bool: iterate locator.nth(i), skip invisible, skip disabled (btn.is_disabled(timeout=100)), scroll_into_view(timeout=1500), click(timeout=2000). Returns True on first success.

12. _is_button_actionable(page, selector) -> bool: same iteration without clicking; returns True if any matching button is visible AND enabled.

13. UPDATE apply_to_job — replace the stub with the full multi-step loop:
    a. Inside loop (max C.MAX_FORM_STEPS):
       - log step number
       - upload_cv_if_needed
       - (counts) = autofill_known_fields; log them
       - uncheck_follow_company
       - log visible button texts (first 6 enabled, max 30 scanned) for diagnostics
       - LOOP DETECTION: track (n_total, n_required) fingerprint. If same as previous step for 2 consecutive iterations → save debug screenshot, log unfilled field details, dismiss modal, return ("error:no_progress", meta).
       - if has_unfilled_required: brute_force_fill_required(aggressive=False), log count.
       - Determine button states: submit_actionable / review_actionable / next_actionable.
       - If NONE actionable: aggressive brute-force, recheck button states.
       - Decision tree:
          * submit_actionable AND C.DRY_RUN → discard, return ("dry_run:discarded", meta).
          * submit_actionable AND NOT C.DRY_RUN → click submit, wait up to 8000 ms for confirmation toast (regex matching "Bewerbung gesendet|Bewerbung wurde|Application sent|Your application was sent"). Return "submitted" if confirmed, else "submitted:unverified".
          * review_actionable → click review → continue.
          * next_actionable → click next → continue.
          * Nothing actionable → log diagnostics, save screenshot, discard, return ("error:no_button", meta).
    b. If loop hits MAX_FORM_STEPS: save screenshot, discard, return ("error:max_steps", meta).

Use English log messages. Code should pass `python -m py_compile`.
```

**✅ Checkpoint:** Run `python agent/apply.py` (with `DRY_RUN=True` and at least one valid LinkedIn login). The agent searches, opens up to 2 jobs, walks through every modal step including radio buttons, and dismisses at the submit page. Log shows `→ dry_run:discarded` for each job.

---

## Step 8 — Google Sheets logging

**🎯 Goal:** Replace the `sheets.py` stub with a real `SheetsClient` that appends one row per submitted application.

**💡 Why this matters:** Every agent benefits from an **observability layer**. We use a Service Account (no OAuth dance) so the agent can write headlessly. The headers in the Sheet match `C.SHEET_HEADERS` exactly. If the JSON key file is missing, the client degrades gracefully and the agent still works.

**▶️ How to run:** Paste the prompt below into Claude Code.

**📋 Prompt:**

```text
Replace agent/sheets.py with a real Google Sheets integration.

Use gspread + google.oauth2.service_account.Credentials.

Class SheetsClient:
- __init__():
    self.worksheet = None
    If C.SERVICE_ACCOUNT_FILE does not exist, print a warning (English) explaining how to create one and return — agent must still work without sheets.
    Else: load credentials with scopes ['https://www.googleapis.com/auth/spreadsheets', 'https://www.googleapis.com/auth/drive']. Open the sheet by C.SHEET_ID. Pick worksheet by C.SHEET_TAB or fall back to sh.sheet1. Call _ensure_headers().
- _ensure_headers():
    If worksheet row 1 doesn't match C.SHEET_HEADERS, append C.SHEET_HEADERS as the first row (when empty), or log a warning that schema differs.
- append_application(*, company, title, location, job_url, status, phone, salary, cv):
    Build a row [Date YYYY-MM-DD, Time HH:MM, company, title, location, job_url, status, phone, salary, cv].
    Worksheet.append_row(row, value_input_option="USER_ENTERED").
    Wrap in try/except, log failures but don't crash.

Top-of-file docstring lists the one-time setup steps:
1. Google Cloud Console → new project.
2. Enable Sheets API and Drive API.
3. Create service account → download JSON key as service_account.json.
4. Share the target Google Sheet with the service-account's client_email as Editor.
5. Set C.SHEET_ID to the spreadsheet ID from the URL.

Keep under 110 lines.
```

**✅ Checkpoint:** With a valid `service_account.json` and a shared sheet, running `python agent/apply.py` (with `DRY_RUN=False`, `MAX_APPLICATIONS_PER_RUN=1`) submits one application and appends one row to the sheet. Without the JSON, the agent still runs (only the sheet-append step is skipped).

---

## Step 9 — Verification dry run (no Claude Code prompt)

**🎯 Goal:** Confirm the full agent works end-to-end.

**💡 Why this matters:** This is the moment of truth. Every architectural choice from Steps 1–8 comes together.

**▶️ How to run:** Run these commands in the terminal — NO Claude Code prompt needed.

```bash
cd ~/linkedin-agent/agent

# 1. Place your CV
cp ~/path/to/your_cv.pdf cv/your_cv.pdf

# 2. Pre-fill profile from CV
python parse_cv.py

# 3. Open profile.json — fill remaining fields (salary, skills_years, language levels)
# Use Claude Code:  "Open profile.json and walk me through what to fill in for a Software Engineer with 5 years of experience."

# 4. One-time LinkedIn login (only if not done in Step 3)
python login.py

# 5. Adjust your search in config.py
# Use Claude Code:  "In config.py, change SEARCH_KEYWORDS to 'Data Scientist' and SEARCH_LOCATION to 'Munich'."

# 6. Dry run
python apply.py
```

**✅ Checkpoint:** Browser opens, runs your search, opens up to 2 jobs, walks every modal step, dismisses before submit. Log shows `→ dry_run:discarded` and no error states.

---

## Final slide — Wrap-up

**🎯 What you've built**

In 60 minutes, you went from an empty folder to a working AI agent that:

- Authenticates once and re-uses the session for weeks
- Searches LinkedIn with your criteria
- Reads each job's application modal (including Shadow-DOM-hidden elements)
- Answers questions based on your CV via pattern inference + token-based skill matching
- Handles every field type — text inputs, selects, radio buttons, checkboxes
- Navigates multi-step forms and detects the final submit page
- Falls back gracefully when it doesn't recognize a question
- Detects loops and never hangs
- Logs every submission to Google Sheets
- Respects a configurable rate limit

**🚀 Ideas to extend it (homework)**

1. Replace the brute-force fallback with a **Claude API call** that reads the unknown question + your CV PDF and produces a context-aware answer.
2. Add a **relevance filter**: before applying, ask an LLM whether the job description fits your CV; skip if not.
3. **Schedule** the agent with `cron` for one run per morning at 09:00.
4. Add **salary parsing** from the job description and only apply if it meets `salary_expectation`.

**⚠️ Compliance reminder**

LinkedIn's Terms of Service prohibit automated interaction. Use this tool only on a **test account** or with explicit permission. Account suspension is real. You take responsibility.
