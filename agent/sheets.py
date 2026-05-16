"""Google Sheets integration via Service Account.

One-time setup:
    1. Google Cloud Console → create / select a project.
    2. Enable APIs: "Google Sheets API" AND "Google Drive API".
    3. Create a Service Account (IAM → Service Accounts).
    4. Generate a JSON key → save it as `service_account.json` in the project root.
    5. SHARE your Google Sheet with the service-account email (Editor role).
       The email is the "client_email" field inside the JSON key file.
"""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Optional

import config as C
import gspread
from google.oauth2.service_account import Credentials

_SCOPES = [
    "https://www.googleapis.com/auth/spreadsheets",
    "https://www.googleapis.com/auth/drive",
]


class SheetsClient:
    def __init__(self) -> None:
        self.worksheet: Optional[gspread.Worksheet] = None
        if not Path(C.SERVICE_ACCOUNT_FILE).exists():
            print(
                f"⚠️  {C.SERVICE_ACCOUNT_FILE} not found — Sheets logging disabled. "
                "See the setup notes at the top of sheets.py."
            )
            return
        try:
            creds = Credentials.from_service_account_file(C.SERVICE_ACCOUNT_FILE, scopes=_SCOPES)
            client = gspread.authorize(creds)
            sh = client.open_by_key(C.SHEET_ID)
            try:
                self.worksheet = sh.worksheet(C.SHEET_TAB)
            except gspread.WorksheetNotFound:
                # Fall back to the first tab.
                self.worksheet = sh.sheet1
            self._ensure_headers()
        except Exception as e:
            print(f"⚠️  Sheets init failed: {e}")
            self.worksheet = None

    def _ensure_headers(self) -> None:
        if not self.worksheet:
            return
        first_row = self.worksheet.row_values(1)
        if first_row != C.SHEET_HEADERS:
            if not first_row:
                self.worksheet.append_row(C.SHEET_HEADERS, value_input_option="RAW")
            else:
                print(
                    f"ℹ️  Sheet headers differ from expected schema: {first_row}\n"
                    f"   Expected: {C.SHEET_HEADERS}\n"
                    f"   (Entries will still be written into the first "
                    f"{len(C.SHEET_HEADERS)} columns.)"
                )

    def append_application(
        self,
        *,
        company: str,
        title: str,
        location: str,
        job_url: str,
        status: str,
        phone: str,
        salary: str,
        cv: str,
    ) -> None:
        if not self.worksheet:
            return
        now = datetime.now()
        row = [
            now.strftime("%Y-%m-%d"),
            now.strftime("%H:%M"),
            company,
            title,
            location,
            job_url,
            status,
            phone,
            salary,
            cv,
        ]
        try:
            self.worksheet.append_row(row, value_input_option="USER_ENTERED")
        except Exception as e:
            print(f"⚠️  Sheets append failed: {e}")
