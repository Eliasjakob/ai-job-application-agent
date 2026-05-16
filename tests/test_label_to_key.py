"""Tests for `label_to_key` — token-based label → profile-key mapping.

This is the most important test file for correctness: it explicitly guards
against false-positive substring matches that earlier versions of the agent
suffered from (e.g. "land" matching inside "Deutschland").
"""

from agent.apply import label_to_key


def test_email_label():
    assert label_to_key("E-Mail-Adresse") == "email"
    assert label_to_key("Email Address") == "email"


def test_phone_labels():
    assert label_to_key("Telefon") == "phone_local"
    assert label_to_key("Mobilnummer") == "phone_local"
    assert label_to_key("Handynummer") == "phone_local"
    assert label_to_key("Phone number") == "phone_local"


def test_country_code_specific_to_phone():
    # "Landesvorwahl" must NOT match the generic `land` → `country` rule.
    assert label_to_key("Landesvorwahl") == "phone_country_label"
    assert label_to_key("Phone country code") == "phone_country_label"


def test_country_only_on_standalone_land():
    assert label_to_key("Land") == "country"
    assert label_to_key("Country") == "country"


def test_no_false_positive_for_deutschland():
    # "Wohnhaft in Deutschland" must NOT map to country — the prior bug.
    assert label_to_key("Wohnhaft in Deutschland") is None


def test_postal_code():
    assert label_to_key("Postleitzahl") == "postal_code"
    assert label_to_key("PLZ") == "postal_code"
    assert label_to_key("Postal code") == "postal_code"


def test_language_questions():
    assert label_to_key("Wie gut beherrschen Sie Deutsch?") == "language_de"
    assert label_to_key("Wie gut beherrschen Sie Englisch?") == "language_en"


def test_drivers_license():
    assert label_to_key("Führerschein") == "has_driver_license"
    assert label_to_key("Do you have a drivers license?") == "has_driver_license"


def test_unknown_label_returns_none():
    assert label_to_key("Beliebige andere Frage ohne Mapping") is None


def test_empty_label():
    assert label_to_key("") is None
