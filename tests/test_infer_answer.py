"""Tests for `infer_answer` — pattern-based CV inference."""

from agent.apply import _lookup_skill_years, infer_answer

# ─── Experience-years questions ─────────────────────────────────────────────


def test_experience_german_known_skill(profile):
    assert (
        infer_answer(
            "Wie viele Jahre Erfahrung haben Sie mit: Agile Softwareentwicklung?",
            profile,
        )
        == "5"
    )


def test_experience_english_known_skill(profile):
    assert (
        infer_answer(
            "How many years of experience do you have with Python?",
            profile,
        )
        == "4"
    )


def test_experience_multi_token_skill(profile):
    assert (
        infer_answer(
            "How many years of work experience do you have with Microsoft Excel?",
            profile,
        )
        == "8"
    )


def test_experience_unknown_skill_falls_back_to_default(profile):
    # Java is NOT in the profile — should fall back to default_years_of_experience.
    answer = infer_answer(
        "Wie viele Jahre Erfahrung haben Sie mit: Java?",
        profile,
    )
    assert answer == "5"


# ─── Language questions ────────────────────────────────────────────────────


def test_language_german_returns_list(profile):
    answer = infer_answer("Wie gut beherrschen Sie Deutsch?", profile)
    assert isinstance(answer, list)
    assert answer[0] == "Muttersprache oder zweisprachig"
    assert "Native or bilingual proficiency" in answer


def test_language_english_returns_list(profile):
    answer = infer_answer("What is your level of proficiency in English?", profile)
    assert isinstance(answer, list)
    assert answer[0] == "Verhandlungssicher"
    assert "Full professional proficiency" in answer


# ─── Yes/No skill questions ────────────────────────────────────────────────


def test_yes_no_returns_yes(profile):
    # Defensive default: even unknown skills get "Yes".
    assert (
        infer_answer(
            "Bringst du Fachwissen in Microsoft Office mit?",
            profile,
        )
        == "Yes"
    )


def test_yes_no_unknown_skill_still_yes(profile):
    # Yes/No pattern is intentionally optimistic — defensive default.
    assert infer_answer("Are you familiar with Kubernetes?", profile) == "Yes"


# ─── No pattern match ──────────────────────────────────────────────────────


def test_unknown_question_returns_none(profile):
    assert infer_answer("Some random question that matches nothing?", profile) is None


# ─── Direct skill-years lookup ─────────────────────────────────────────────


def test_lookup_skill_years_exact(profile):
    assert _lookup_skill_years("excel", profile) == "8"


def test_lookup_skill_years_token_subset(profile):
    # Multi-token skill should still find single-token entries.
    assert _lookup_skill_years("project management methodology", profile) == "5"


def test_lookup_skill_years_unknown(profile):
    assert _lookup_skill_years("kubernetes", profile) is None
