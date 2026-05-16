"""Shared fixtures for unit tests."""

import sys
from pathlib import Path

import pytest

# Make the `agent` package importable AND make `agent/` itself a path entry,
# so `apply.py`'s internal `import config as C` resolves without packaging.
_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(_ROOT))
sys.path.insert(0, str(_ROOT / "agent"))


@pytest.fixture
def profile() -> dict:
    """A representative profile used across tests.

    Mirrors the structure of `agent/profile.json` but with concrete numbers
    chosen so the test assertions are unambiguous (e.g. excel=8, python=4).
    """
    return {
        "first_name": "Test",
        "last_name": "User",
        "email": "test@example.com",
        "phone_local": "1234567890",
        "city": "Berlin",
        "postal_code": "10115",
        "country": "Deutschland",
        "years_of_experience": "5",
        "default_years_of_experience": "5",
        "language_de": "Muttersprache oder zweisprachig",
        "language_de_alternatives": [
            "Native or bilingual proficiency",
            "Native",
            "Fluent",
        ],
        "language_en": "Verhandlungssicher",
        "language_en_alternatives": [
            "Full professional proficiency",
            "Professional working proficiency",
            "Fluent",
        ],
        "skills_known": [
            "agile",
            "scrum",
            "python",
            "sql",
            "excel",
            "microsoft office",
            "project management",
        ],
        "skills_years": {
            "agile": "5",
            "scrum": "5",
            "python": "4",
            "sql": "4",
            "excel": "8",
            "microsoft office": "8",
            "project management": "5",
        },
    }
