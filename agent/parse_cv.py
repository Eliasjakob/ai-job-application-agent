"""Lightweight CV parser that pre-fills profile.json from your PDF.

How it works:
  1. Reads the PDF in cv/your_cv.pdf
  2. Extracts the most common fields with simple regex:
        email, phone, postal code, full name (first non-empty line)
  3. Patches the existing profile.json with the extracted values.

This does NOT replace manual review — open profile.json afterwards and
double-check skills, language proficiency, salary expectation, etc.

Usage:
    python parse_cv.py              # uses cv/your_cv.pdf
    python parse_cv.py path/to.pdf  # custom path
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import config as C

try:
    from pypdf import PdfReader
except ImportError:
    print("Missing dependency. Run: pip install pypdf")
    sys.exit(1)


EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
PHONE_RE = re.compile(r"(\+?\d[\d\s\-/().]{8,}\d)")
POSTAL_RE = re.compile(r"\b(\d{5})\b\s+([A-ZÄÖÜ][\w\säöüÄÖÜß-]+)")  # 12345 City


def extract_text(pdf_path: Path) -> str:
    reader = PdfReader(str(pdf_path))
    pages = []
    for page in reader.pages:
        try:
            pages.append(page.extract_text() or "")
        except Exception:
            pages.append("")
    return "\n".join(pages)


def parse_full_name(text: str) -> str:
    """Heuristic: the first non-empty line is usually the candidate's name."""
    for line in text.splitlines():
        line = line.strip()
        # Skip very short or all-uppercase headers like "CV"
        if 3 < len(line) < 60 and not line.isupper() and " " in line:
            # Letters + maybe accents, no digits in a name
            if re.fullmatch(r"[A-Za-zÄÖÜäöüß\s.\-']+", line):
                return line
    return ""


def parse_cv(pdf_path: Path) -> dict:
    text = extract_text(pdf_path)
    out: dict = {}

    email_match = EMAIL_RE.search(text)
    if email_match:
        out["email_cv"] = email_match.group(0)

    phone_match = PHONE_RE.search(text)
    if phone_match:
        raw = re.sub(r"[\s\-/().]+", "", phone_match.group(1))
        out["phone"] = raw
        if raw.startswith("+49") and len(raw) > 3:
            out["phone_local"] = raw[3:]
        elif raw.startswith("0049"):
            out["phone_local"] = raw[4:]

    postal_match = POSTAL_RE.search(text)
    if postal_match:
        out["postal_code"] = postal_match.group(1)
        out["city"] = postal_match.group(2).strip()

    full = parse_full_name(text)
    if full:
        out["full_name"] = full
        parts = full.split()
        out["first_name"] = parts[0]
        out["last_name"] = parts[-1]

    return out


def main() -> int:
    pdf_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(C.CV_PATH)
    if not pdf_path.exists():
        print(f"❌ CV not found: {pdf_path}")
        print(
            "   Put your CV PDF at agent/cv/your_cv.pdf "
            "or pass a path: python parse_cv.py path/to/cv.pdf"
        )
        return 1

    print(f"→ Parsing {pdf_path.name} …")
    extracted = parse_cv(pdf_path)
    if not extracted:
        print("⚠️  Could not extract any fields from your CV.")
        return 1

    print("✓ Extracted:")
    for k, v in extracted.items():
        print(f"    {k}: {v}")

    profile_path = Path(C.PROFILE_FILE)
    if profile_path.exists():
        profile = json.loads(profile_path.read_text(encoding="utf-8"))
    else:
        profile = {}
    profile.update(extracted)
    profile_path.write_text(
        json.dumps(profile, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    print("\n✓ profile.json updated.")
    print(
        "  → Open profile.json now and review/fill the remaining fields "
        "(skills, language levels, salary expectation, etc.)."
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
