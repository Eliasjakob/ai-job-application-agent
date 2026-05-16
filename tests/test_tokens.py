"""Tests for the `_tokens` helper used in skill matching."""

from agent.apply import _tokens


def test_basic_split():
    assert _tokens("Hello World") == {"hello", "world"}


def test_min_length_filter():
    # Single-character tokens are dropped (would cause false-positive substring matches).
    assert "a" not in _tokens("a quick test")
    assert "i" not in _tokens("python sql i r")


def test_special_characters_kept():
    # &, +, #, . are allowed inside skill names like "C#" or "C++".
    assert "c#" in _tokens("c# expertise")
    assert "c++" in _tokens("c++ experience")


def test_umlauts_preserved():
    assert "berufserfahrung" in _tokens("Berufserfahrung")
    assert "kündigung" in _tokens("Kündigungsfrist") or "kündigungsfrist" in _tokens(
        "Kündigungsfrist"
    )


def test_empty_string():
    assert _tokens("") == set()


def test_returns_lowercased():
    tokens = _tokens("Python SQL Microsoft Office")
    assert all(t == t.lower() for t in tokens)
