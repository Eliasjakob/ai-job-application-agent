# Architecture

## The mental model: perception → decision → action

```
┌──────────────────────────────────────────────────────────────┐
│                       For every job:                         │
│                                                              │
│   ┌──────────┐    ┌──────────┐    ┌──────────┐    ┌────────┐ │
│   │ PERCEIVE │ →  │  DECIDE  │ →  │   ACT    │ →  │  LOG   │ │
│   │ (DOM)    │    │ (logic)  │    │ (click,  │    │ (file, │ │
│   │          │    │          │    │  fill)   │    │ Sheet) │ │
│   └──────────┘    └──────────┘    └──────────┘    └────────┘ │
└──────────────────────────────────────────────────────────────┘
            ↑                                            │
            └────────── observe new state ───────────────┘
```

Per step inside the application modal, the agent:

1. **Perceives** the current state of the modal (collect all visible labels + their inputs in one Browser-roundtrip)
2. **Decides** an answer for each field (pattern inference → direct mapping → defaults)
3. **Acts** by filling inputs, selecting dropdowns, clicking radio buttons
4. **Checks** which navigation button is enabled (Submit / Review / Next)
5. **Navigates** to the next step or finishes / dismisses

The loop continues until **Submit** is the visible & enabled button. Then the agent either clicks it (real run) or dismisses the modal (dry run).

---

## Code components

```
        ┌──────────────────────┐
        │      apply.py        │ ← orchestration + per-step loop
        └──────────┬───────────┘
                   │
        ┌──────────┼───────────────────────────┐
        │          │                           │
   ┌────▼────┐ ┌───▼────┐ ┌─────────┐ ┌────────▼─────┐
   │ config  │ │ login  │ │ sheets  │ │  parse_cv    │
   │  .py    │ │  .py   │ │  .py    │ │   .py        │
   └─────────┘ └────────┘ └─────────┘ └──────────────┘
        │
        ▼
   ┌──────────────────────────────────────────────────┐
   │ profile.json    your_cv.pdf    jobs.txt          │
   │ (your data)     (your CV)      (optional URLs)   │
   └──────────────────────────────────────────────────┘
```

| File | Purpose |
|---|---|
| **`apply.py`** | Main orchestration. Job sourcing → per-job loop → per-step loop. Contains the JS Shadow-DOM traversal, autofill, brute-force fallback, navigation. |
| **`config.py`** | All knobs: search params, behavior flags (`DRY_RUN`, rate limits), selectors, label-to-profile-key mapping. |
| **`login.py`** | One-time browser login. Saves cookies/localStorage to `storageState.json` for reuse. |
| **`sheets.py`** | Service-account-based Google Sheets integration. Appends one row per submitted application. |
| **`parse_cv.py`** | Reads your CV PDF and pre-fills `profile.json` (name, email, phone, postal code, city). |
| **`profile.json`** | Your personal data + skills + skills-years map + language proficiency. The agent's "knowledge base". |
| **`your_cv.pdf`** | The actual file uploaded to LinkedIn. |
| **`jobs.txt`** | Optional list of job URLs (overrides search). |

---

## Data flow

```
┌─────────────┐     ┌──────────────┐     ┌─────────────────┐
│ your_cv.pdf │ ──► │ parse_cv.py  │ ──► │  profile.json   │
└─────────────┘     └──────────────┘     └────────┬────────┘
                                                  │
                          ┌───────────────────────┘
                          ▼
                  ┌──────────────┐
                  │   apply.py   │ ──► applications.log + Google Sheet row
                  └───────┬──────┘
                          ▲
              ┌───────────┴────────────┐
              │                        │
        config.py search        storageState.json
        ───────────────         (LinkedIn session)
```

---

## Field-answering pipeline

For every label found inside the modal, `apply.py` runs three layers in order:

### Layer 1 — Pattern inference (`infer_answer`)
Regex against the question text, three categories:
- **Experience questions** (`"How many years of X?"`) → looks up `X` in `profile.skills_years`, falls back to `default_years_of_experience`
- **Language questions** (`"How well do you speak German?"`) → returns `profile.language_de` + a list of synonym labels for fuzzy dropdown matching
- **Yes/No skill questions** (`"Bringst du Fachwissen in X mit?"`) → returns `"Yes"` (defensive default; only fired when the skill clearly appears in the CV)

### Layer 2 — Direct mapping (`label_to_key`)
Token-based matching against `LABEL_TO_PROFILE_KEY` in `config.py`. Example: a label containing `"E-Mail"` maps to `profile.email`. The token-based check prevents false positives (e.g. "Wohnhaft in Deutschland" no longer matches the `land`→`country` rule).

### Layer 3 — Brute-force fallback (`brute_force_fill_required`)
If a required field is still empty after layers 1 & 2:
- Text/number inputs → fill with `default_years_of_experience` (default `"5"`)
- Selects → try `"Yes"` / `"Ja"`, else first real (non-placeholder) option, language dropdowns → last option (highest proficiency)
- Radio groups → try `"Ja"` / `"Yes"`, else first option

The agent never pauses or asks the user. If a question can't be answered, it gets a defensive default.

---

## Navigation logic

After autofill + brute-force, the agent checks three button states:

```python
submit_actionable = is_button_actionable(SUBMIT_BTN)
review_actionable = is_button_actionable(REVIEW_BTN)
next_actionable   = is_button_actionable(NEXT_BTN)
```

Priority:

1. **Submit visible & enabled** → real run: click + wait for confirmation toast. Dry run: dismiss modal.
2. **Review enabled** → click (navigates to the submit page in the next iteration)
3. **Next enabled** → click (next step)
4. **Nothing enabled** → aggressive brute-force, recheck; if still nothing → dismiss as error
5. **Same page-fingerprint two iterations in a row** → loop detected → dismiss with `error:no_progress` + save a diagnostic screenshot

---

## Shadow DOM handling

LinkedIn renders the Easy Apply modal inside an **open Shadow Root** under `<div id="interop-outlet">`. `document.querySelectorAll('[role="dialog"]')` returns nothing — but Playwright's locators **traverse open shadow DOMs transparently**, so `page.locator(...)` works.

The form-field collection (`_COLLECT_FIELDS_JS`) implements its own recursive deep-query in JS so the agent's single-roundtrip collection also reaches into shadow DOMs.

---

## Rate limiting

`MAX_APPLICATIONS_PER_HOUR = 5` enforces a rolling 60-minute window. The agent re-counts submitted applications by parsing `applications.log` before every real submit. Even if `MAX_APPLICATIONS_PER_RUN` is set high, the script will stop after 5 successful submissions in any 60-minute window.
