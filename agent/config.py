"""Central configuration for the LinkedIn Easy Apply Agent.

All knobs you would normally want to tweak live here. The agent code imports
this module as `import config as C` and reads everything via `C.<NAME>`.
"""

from pathlib import Path

ROOT = Path(__file__).parent

# ─── Paths ──────────────────────────────────────────────────────────────────
CV_PATH = str(ROOT / "cv" / "your_cv.pdf")
STORAGE_STATE = str(ROOT / "storageState.json")
JOBS_FILE = str(ROOT / "jobs.txt")
PROFILE_FILE = str(ROOT / "profile.json")
LOG_FILE = str(ROOT / "applications.log")
SERVICE_ACCOUNT_FILE = str(ROOT / "service_account.json")

# ─── Search ─────────────────────────────────────────────────────────────────
SEARCH_KEYWORDS = "Software Engineer"
SEARCH_LOCATION = "Berlin"
SEARCH_DISTANCE = 50  # Radius (LinkedIn default unit: km for German locale)
SEARCH_URL = (
    "https://www.linkedin.com/jobs/search/"
    "?keywords={keywords}&location={location}&distance={distance}&f_AL=true"
)
# f_AL=true is LinkedIn's "Easy Apply" filter.

# ─── Behavior ───────────────────────────────────────────────────────────────
DRY_RUN = True  # True = modal is dismissed instead of submitted
MAX_APPLICATIONS_PER_RUN = 2  # per script run
MAX_APPLICATIONS_PER_HOUR = 5  # rolling 60-min window (parsed from log)
HUMAN_DELAY_MS = (250, 700)  # min/max ms between actions
MAX_FORM_STEPS = 8  # safety cap for the multi-step loop
LOCALE = "de-DE"  # LinkedIn UI locale

# ─── Google Sheets ──────────────────────────────────────────────────────────
SHEET_ID = "PUT_YOUR_SHEET_ID_HERE"
SHEET_TAB = "Sheet1"  # adjust if your tab has a different name
SHEET_HEADERS = [
    "Date",
    "Time",
    "Company",
    "Job Title",
    "Location",
    "Job URL",
    "Status",
    "Phone",
    "Salary Expectation",
    "CV",
]

# ─── Selectors ──────────────────────────────────────────────────────────────
# Note: LinkedIn renders the Easy Apply modal inside a Shadow DOM under
# <div id="interop-outlet">. There is NO role=dialog or aria-modal anchor.
# Playwright transparently traverses open Shadow DOMs, so all selectors below
# work at page level. We filter by :visible / explicit text where needed.

# Easy-Apply button on a job detail page.
EASY_APPLY_BTN = (
    'a[aria-label*="Mit LinkedIn"][aria-label*="bewerben"], '
    'a[aria-label*="Easy Apply"], '
    'a[aria-label*="Apply with LinkedIn"], '
    'button[aria-label*="Direkt bewerben"], '
    "button.jobs-apply-button"
)

# Modal indicator (header "Bewerben bei …" / "Apply to …").
MODAL_INDICATOR = ':text-matches("^Bewerben bei", "i"), :text-matches("^Apply to", "i")'

# "Already applied" markers.
ALREADY_APPLIED_INDICATOR = (
    'span:has-text("Bewerbung gesendet"), ' 'span:has-text("Beworben"), ' 'span:has-text("Applied")'
)

# Navigation buttons inside the modal.
NEXT_BTN = (
    'button:has-text("Weiter"), '
    'button[aria-label*="zum nächsten Schritt"], '
    'button[aria-label*="Continue to next step"], '
    'button:has-text("Next")'
)
REVIEW_BTN = (
    'button:has-text("Bewerbung überprüfen"), '
    'button:has-text("Überprüfen"), '
    'button:has-text("Review your application")'
)
SUBMIT_BTN = (
    'button:has-text("Bewerbung senden"), '
    'button:has-text("Bewerbung absenden"), '
    'button:has-text("Submit application"), '
    'button[aria-label*="Bewerbung senden"], '
    'button[aria-label*="Bewerbung absenden"], '
    'button[aria-label*="Submit application"], '
    'button[data-control-name*="submit_unify"], '
    "button[data-live-test-job-apply-submit-button]"
)

# "X" button (top-right) to close the modal.
MODAL_CLOSE_BTN = 'button[aria-label*="schließen"], ' 'button[aria-label*="Dismiss"]'
# Confirmation button after clicking X ("Discard your application?").
DISCARD_CONFIRM_BTN = 'button:has-text("Verwerfen"), ' 'button:has-text("Discard")'

# Hidden file input for CV upload.
CV_UPLOAD_INPUT = 'input[type="file"]'

# Job cards in the search-result list.
JOB_CARD_LINK = 'a.job-card-list__title, a.job-card-container__link, a[href*="/jobs/view/"]'

# Selectors on the job detail page (for sheet metadata).
JOB_TITLE_SEL = "h1.job-details-jobs-unified-top-card__job-title, h1.t-24, h1"
JOB_COMPANY_SEL = (
    ".job-details-jobs-unified-top-card__company-name a, "
    ".jobs-unified-top-card__company-name a, "
    '[class*="job"] a[href*="/company/"]'
)
JOB_LOCATION_SEL = (
    ".job-details-jobs-unified-top-card__primary-description-container span:first-child, "
    ".jobs-unified-top-card__bullet"
)

# "Follow company"-checkbox we actively uncheck.
FOLLOW_CHECKBOX_LABEL = (
    'label:has-text("Folgen Sie"), '
    'label:has-text("um stets auf dem Laufenden"), '
    'label:has-text("Follow"):has-text("stay up to date")'
)

# ─── Field-Mapping: label text → profile.json key ───────────────────────────
# Matched token-based: every word of the needle must appear in the label text.
LABEL_TO_PROFILE_KEY = {
    "e-mail-adresse": "email",
    "e-mail": "email",
    "email": "email",
    "landesvorwahl": "phone_country_label",
    "phone country code": "phone_country_label",
    "country code": "phone_country_label",
    "handynummer": "phone_local",
    "telefon": "phone_local",
    "phone number": "phone_local",
    "mobilnummer": "phone_local",
    "stadt": "city",
    "wohnort": "city",
    "city": "city",
    "postleitzahl": "postal_code",
    "plz": "postal_code",
    "postal": "postal_code",
    "zip": "postal_code",
    "land": "country",
    "country": "country",
    "gehalt": "salary_expectation",
    "salary": "salary_expectation",
    "kündigung": "notice_period_months",
    "kuendigung": "notice_period_months",
    "notice": "notice_period_months",
    "arbeitserlaubnis": "work_authorization_de",
    "work authorization": "work_authorization_de",
    "aufenthaltserlaubnis": "work_authorization_de",
    "berufserfahrung": "years_of_experience",
    "experience": "years_of_experience",
    "years of experience": "years_of_experience",
    # Language proficiency
    "deutsch beherrschen": "language_de",
    "wie gut beherrschen sie deutsch": "language_de",
    "deutschkenntnisse": "language_de",
    "german": "language_de",
    "englisch beherrschen": "language_en",
    "wie gut beherrschen sie englisch": "language_en",
    "englischkenntnisse": "language_en",
    "english": "language_en",
    # Location / Remote
    "umzug": "willing_to_relocate",
    "relocate": "willing_to_relocate",
    "umziehen": "willing_to_relocate",
    "remote": "remote_work_ok",
    "homeoffice": "remote_work_ok",
    # Travel
    "reisebereit": "willing_to_travel",
    "reisebereitschaft": "willing_to_travel",
    "willing to travel": "willing_to_travel",
    "travel": "willing_to_travel",
    "geschäftsreisen": "willing_to_travel",
    "dienstreisen": "willing_to_travel",
    # Driver's license
    "führerschein": "has_driver_license",
    "driver license": "has_driver_license",
    "drivers license": "has_driver_license",
    "fahrerlaubnis": "has_driver_license",
    # Start date
    "eintrittsdatum": "earliest_start_date",
    "frühestes eintrittsdatum": "earliest_start_date",
    "wann können sie anfangen": "earliest_start_date",
    "earliest start date": "earliest_start_date_en",
    "start date": "earliest_start_date_en",
    "available from": "earliest_start_date_en",
    "verfügbar ab": "earliest_start_date",
    "sofort verfügbar": "available_immediately",
    # Employment status
    "aktuell beschäftigt": "currently_employed",
    "currently employed": "currently_employed",
}

# Profile keys whose value is best applied via <select>.select_option().
DROPDOWN_KEYS = {
    "phone_country_label",
    "work_authorization_de",
    "language_de",
    "language_en",
    "willing_to_relocate",
    "remote_work_ok",
    "willing_to_travel",
    "has_driver_license",
    "currently_employed",
}

# Strings that mark a not-yet-selected dropdown.
EMPTY_DROPDOWN_PLACEHOLDERS = (
    "option auswählen",
    "select an option",
    "wählen sie",
    "bitte auswählen",
)
