"""LinkedIn Easy-Apply Agent.

Hinweis zur Architektur:
  LinkedIn rendert das Easy-Apply-Modal seit 2025 in einem Shadow DOM
  (<div id="interop-outlet">) ohne role=dialog/aria-modal. Es gibt keinen
  abgegrenzten Modal-Container. Playwright traversiert Shadow DOM transparent,
  daher arbeiten alle Funktionen direkt auf der Page mit :visible-Filter.
"""

from __future__ import annotations

import json
import random
import re
import sys
import time
import urllib.parse
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, Tuple

import config as C
from playwright.sync_api import (
    Locator,
    Page,
    sync_playwright,
)
from playwright.sync_api import (
    TimeoutError as PWTimeout,
)
from sheets import SheetsClient

# ─── Hilfsfunktionen ────────────────────────────────────────────────────────


def human_pause() -> None:
    lo, hi = C.HUMAN_DELAY_MS
    time.sleep(random.uniform(lo, hi) / 1000)


def log(message: str) -> None:
    line = f"[{datetime.now().isoformat(timespec='seconds')}] {message}"
    print(line)
    with open(C.LOG_FILE, "a", encoding="utf-8") as f:
        f.write(line + "\n")


def load_profile() -> dict:
    with open(C.PROFILE_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def load_job_urls_from_file() -> list[str]:
    if not Path(C.JOBS_FILE).exists():
        return []
    urls: list[str] = []
    for raw in Path(C.JOBS_FILE).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line and not line.startswith("#"):
            urls.append(line)
    return urls


# ─── Rate-Limit ─────────────────────────────────────────────────────────────

_LOG_TS_PATTERN = re.compile(r"^\[(?P<ts>[0-9T:\-]+)\].*→ submitted\b")


def count_recent_submissions(window_hours: int = 1) -> int:
    p = Path(C.LOG_FILE)
    if not p.exists():
        return 0
    cutoff = datetime.now() - timedelta(hours=window_hours)
    count = 0
    for line in p.read_text(encoding="utf-8").splitlines():
        m = _LOG_TS_PATTERN.match(line)
        if not m:
            continue
        try:
            ts = datetime.fromisoformat(m.group("ts"))
        except ValueError:
            continue
        if ts >= cutoff:
            count += 1
    return count


# ─── Job-Sourcing ───────────────────────────────────────────────────────────


def collect_job_urls_from_search(page: Page, limit: int) -> list[str]:
    url = C.SEARCH_URL.format(
        keywords=urllib.parse.quote(C.SEARCH_KEYWORDS),
        location=urllib.parse.quote(C.SEARCH_LOCATION),
        distance=getattr(C, "SEARCH_DISTANCE", 25),
    )
    log(f"Search: {url}")
    page.goto(url, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(1500)

    seen: list[str] = []
    for _ in range(8):
        cards = page.locator(C.JOB_CARD_LINK)
        count = cards.count()
        for i in range(count):
            href = cards.nth(i).get_attribute("href") or ""
            if not href:
                continue
            full = href if href.startswith("http") else f"https://www.linkedin.com{href}"
            full = full.split("?")[0]
            if "/jobs/view/" not in full:
                continue
            if full not in seen:
                seen.append(full)
                if len(seen) >= limit:
                    return seen
        page.mouse.wheel(0, 1500)
        human_pause()
    return seen


def extract_job_meta(page: Page) -> dict:
    def safe_text(sel: str) -> str:
        try:
            loc = page.locator(sel).first
            if loc.count() and loc.is_visible(timeout=500):
                return (loc.inner_text(timeout=1500) or "").strip()
        except Exception:
            pass
        return ""

    return {
        "title": safe_text(C.JOB_TITLE_SEL),
        "company": safe_text(C.JOB_COMPANY_SEL),
        "location": safe_text(C.JOB_LOCATION_SEL),
    }


# ─── Modal-Handling ─────────────────────────────────────────────────────────


def is_modal_open(page: Page, timeout_ms: int = 1000) -> bool:
    """Mehrere Indikatoren parallel — Polling bis timeout."""
    deadline = time.time() + (timeout_ms / 1000)
    while time.time() < deadline:
        try:
            if page.get_by_text("Bewerben bei").first.is_visible(timeout=80):
                return True
        except Exception:
            pass
        try:
            if page.get_by_text("Apply to").first.is_visible(timeout=80):
                return True
        except Exception:
            pass
        try:
            if (
                page.locator(
                    'button:has-text("Bewerbung senden"), '
                    'button:has-text("Bewerbung absenden"), '
                    'button:has-text("Submit application")'
                ).count()
                > 0
            ):
                return True
        except Exception:
            pass
        try:
            if page.get_by_text("Kontaktinfo", exact=True).first.is_visible(timeout=80):
                return True
        except Exception:
            pass
        time.sleep(0.1)
    return False


def already_applied(page: Page) -> bool:
    try:
        return page.locator(C.ALREADY_APPLIED_INDICATOR).first.is_visible(timeout=1000)
    except PWTimeout:
        return False


def open_easy_apply(page: Page) -> bool:
    btn = page.locator(C.EASY_APPLY_BTN).first
    try:
        btn.wait_for(state="visible", timeout=5000)
    except PWTimeout:
        log("    ! Easy Apply button not visible")
        return False
    aria = btn.get_attribute("aria-label") or "(kein aria-label)"
    log(f"    · Apply button found: {aria!r}")

    # Up to 2 attempts — LinkedIn sometimes swallows the first click.
    for attempt in range(1, 3):
        try:
            btn.scroll_into_view_if_needed(timeout=1500)
            btn.click(timeout=2000)
        except Exception as e:
            log(f"    ! Click error (attempt {attempt}): {e}")
            page.wait_for_timeout(800)
            continue
        log(f"    · Apply button clicked (attempt {attempt}), waiting for modal …")
        if is_modal_open(page, timeout_ms=7000):
            human_pause()
            log("    ✓ Modal open")
            return True
        if attempt == 1:
            log("    · Modal did not appear — retrying …")
            page.wait_for_timeout(1200)

    shot = Path(C.LOG_FILE).parent / f"debug_modal_miss_{int(time.time())}.png"
    try:
        page.screenshot(path=str(shot))
        log(f"    ! Modal not detected — screenshot: {shot.name}")
    except Exception:
        log("    ! Modal not detected (screenshot failed)")
    return False


def upload_cv_if_needed(page: Page) -> bool:
    file_inputs = page.locator(C.CV_UPLOAD_INPUT)
    if file_inputs.count() == 0:
        return False
    cv_path = Path(C.CV_PATH)
    if not cv_path.exists():
        log(f"⚠️  CV not found: {cv_path}")
        return False
    try:
        file_inputs.first.set_input_files(str(cv_path))
        log(f"✓ CV uploaded: {cv_path.name}")
        time.sleep(0.8)
        return True
    except Exception as e:
        log(f"  ! CV upload error: {e}")
        return False


def label_to_key(label_text: str) -> Optional[str]:
    """Token-basierter Match: alle Wörter des Mapping-Keys müssen im Label vorkommen.
    Verhindert False-Positives wie 'land' in 'deutschland'."""
    s_tokens = _tokens(label_text.lower())
    if not s_tokens:
        return None
    best_key: Optional[str] = None
    best_token_count = 0
    for needle, key in C.LABEL_TO_PROFILE_KEY.items():
        n_tokens = _tokens(needle.lower())
        if not n_tokens:
            continue
        if n_tokens.issubset(s_tokens) and len(n_tokens) > best_token_count:
            best_key = key
            best_token_count = len(n_tokens)
    return best_key


# ─── CV-basierte Antwort-Inferenz ───────────────────────────────────────────

EXPERIENCE_QUESTION_PATTERNS = [
    # DE: "Wie viele Jahre Erfahrung … mit X" / "Erfahrung im Bereich X"
    re.compile(
        r"(?:wie\s+viele\s+)?jahre\s+(?:berufs|arbeits)?erfahrung[^?]*?(?:mit|in|im\s+bereich)\s*[:\s]\s*(.+?)[?*\s]*$",
        re.IGNORECASE,
    ),
    # EN: "How many years of [work/professional]? experience […] with/in X"
    re.compile(
        r"years\s+of\s+(?:[\w\-]+\s+)?experience[^?]*?(?:with|in)\s+(.+?)[?*\s]*$",
        re.IGNORECASE,
    ),
    # EN: "How many years of X experience do you (currently) have"
    re.compile(
        r"years\s+of\s+(.+?)\s+experience\s+(?:do\s+you|currently)",
        re.IGNORECASE,
    ),
    # EN allgemein: "experience with/in X"
    re.compile(
        r"\bexperience\s+(?:with|in)\b[\s:]+(.+?)[?*\s]*$",
        re.IGNORECASE,
    ),
]

LANGUAGE_QUESTION_PATTERNS = [
    (
        re.compile(
            r"(?:beherrschen|sprechen|level|niveau|kenntnisse|skills|wie\s+gut|how\s+well)"
            r"[^?]*?(?:deutsch|german)",
            re.IGNORECASE,
        ),
        "language_de",
    ),
    (
        re.compile(
            r"(?:beherrschen|sprechen|level|niveau|kenntnisse|skills|wie\s+gut|how\s+well)"
            r"[^?]*?(?:englisch|english)",
            re.IGNORECASE,
        ),
        "language_en",
    ),
]

YES_NO_QUESTION_PATTERN = re.compile(
    r"(?:bringen|bringst|haben\s+sie|hast\s+du|do\s+you\s+have|kennen\s+sie|sind\s+sie|are\s+you)"
    r"[^?]*?"
    r"(?:fachwissen|expertise|kenntnisse|skills|erfahrung|experience|familiar|proficient|comfortable)"
    r"[^?]*?(?:in|im|mit|with)\s+(.+?)[?*\s]*$",
    re.IGNORECASE,
)

# Skills brauchen mindestens diese Länge, damit Substring-Match wenig Fehlauslösungen erzeugt.
_SKILL_TOKEN_RE = re.compile(r"[a-zäöüß0-9&+#.]+", re.IGNORECASE)


def _tokens(s: str) -> set:
    return {t.lower() for t in _SKILL_TOKEN_RE.findall(s) if len(t) >= 2}


def _lookup_skill_years(question_skill: str, profile: dict) -> Optional[str]:
    """Sucht den im Profil hinterlegten Erfahrungswert für den Skill aus der Frage.
    Token-basiert: ein Skill aus skills_years matcht, wenn ALLE seine Tokens
    im Skill-Text der Frage vorkommen (Wort-genau, nicht Substring)."""
    s = question_skill.lower().strip().strip(":?*").strip()
    if not s:
        return None
    skills_years = profile.get("skills_years", {})
    if s in skills_years:
        return str(skills_years[s])
    s_tokens = _tokens(s)
    if not s_tokens:
        return None
    best_years = None
    best_token_count = 0
    for known, years in skills_years.items():
        k_tokens = _tokens(known)
        if not k_tokens:
            continue
        if k_tokens.issubset(s_tokens) and len(k_tokens) > best_token_count:
            best_years = str(years)
            best_token_count = len(k_tokens)
    return best_years


def _skill_in_known(question_skill: str, profile: dict) -> bool:
    s = question_skill.lower().strip().strip(":?*").strip()
    if not s:
        return False
    s_tokens = _tokens(s)
    if not s_tokens:
        return False
    for known in profile.get("skills_known", []):
        k_tokens = _tokens(known)
        if k_tokens and k_tokens.issubset(s_tokens):
            return True
    return False


def infer_answer(question_text: str, profile: dict):
    """Tries to derive a sensible answer from the question text + CV profile.
    Rückgabe: str, list[str] (Sprache: primary + alternatives) oder None.
    Bei unbekanntem Skill → Default-Werte (default_years_of_experience / 'Yes')."""
    text = question_text.strip()

    # 1) "Wie viele Jahre Erfahrung mit X?" / "Years of experience with X?"
    for pattern in EXPERIENCE_QUESTION_PATTERNS:
        m = pattern.search(text)
        if m:
            skill = m.group(1)
            years = _lookup_skill_years(skill, profile)
            if years is not None:
                return years
            # Skill unbekannt → Default-Erfahrung
            default = profile.get("default_years_of_experience") or profile.get(
                "years_of_experience"
            )
            return str(default) if default else None

    # 2) Sprachfragen — Liste mit primary + alternatives für robustes Dropdown-Match
    for pattern, key in LANGUAGE_QUESTION_PATTERNS:
        if pattern.search(text):
            primary = profile.get(key)
            alternatives = profile.get(f"{key}_alternatives", [])
            candidates = []
            if primary:
                candidates.append(str(primary))
            for alt in alternatives:
                if alt:
                    candidates.append(str(alt))
            return candidates if candidates else None

    # 3) Yes/No-Skill-Fragen — Skill bekannt → "Yes", sonst auch "Yes" als defensiver Default
    m = YES_NO_QUESTION_PATTERN.search(text)
    if m:
        return "Yes"

    return None


def autofill_known_fields(page: Page, profile: dict) -> tuple:
    """Geht alle sichtbaren Labels durch (1 Browser-Roundtrip für die Sammlung).
    Reihenfolge: 1) Pattern-Inferenz, 2) Direkt-Mapping.
    Returns: (total_fields, required_fields, filled, no_match)"""
    fields = _collect_visible_form_fields(page)
    n_total = len(fields)
    n_required = sum(1 for f in fields if f.get("required"))
    n_filled = 0
    n_no_match = 0
    for f in fields:
        clean_text = f["text"].rstrip("*").strip().rstrip("?").strip()
        if not clean_text:
            continue

        value = infer_answer(clean_text, profile)
        force_dropdown = False
        if value is None:
            key = label_to_key(clean_text)
            if key and key in profile:
                value = str(profile[key])
                force_dropdown = key in C.DROPDOWN_KEYS
        if value is None:
            n_no_match += 1
            continue

        try:
            if f["tag"] == "radio_group":
                if f.get("value"):
                    continue  # bereits ausgewählt
                if _check_radio_group(page, f, value):
                    n_filled += 1
                continue
            target = page.locator(f'[id="{f["id"]}"]').first
            if f["tag"] == "select" or force_dropdown:
                if _is_select_unfilled_state(f):
                    _select_dropdown(target, value)
                    n_filled += 1
            else:
                if not f.get("value"):
                    fill_value = value[0] if isinstance(value, (list, tuple)) and value else value
                    target.fill(str(fill_value))
                    n_filled += 1
        except Exception as e:
            log(f"    ! Could not set field '{clean_text[:50]}' : {e}")
    return (n_total, n_required, n_filled, n_no_match)


def _check_radio_group(page: Page, field: dict, value) -> bool:
    """Wählt den passenden Radio-Button in der Gruppe.
    value kann str oder list[str] sein."""
    candidates = list(value) if isinstance(value, (list, tuple)) else [value]
    candidates = [str(c).lower() for c in candidates if c]
    radios = field.get("radios", [])
    if not radios:
        return False
    # 1) exakter / substring Match auf Label
    for v in candidates:
        for r in radios:
            lbl = (r.get("labelText") or "").lower()
            if lbl and (lbl == v or v in lbl or lbl in v):
                return _click_radio(page, r["id"])
    # 2) "Ja"/"Yes" als defensiver Default
    for pref in ("ja", "yes", "sí", "oui"):
        for r in radios:
            if pref in (r.get("labelText") or "").lower():
                return _click_radio(page, r["id"])
    # 3) Erster Radio als letzter Ausweg
    return _click_radio(page, radios[0]["id"])


def _click_radio(page: Page, radio_id: str) -> bool:
    if not radio_id:
        return False
    try:
        # Radio inputs are often visually-hidden — we click the label instead.
        lbl = page.locator(f'label[for="{radio_id}"]').first
        if lbl.is_visible(timeout=300):
            lbl.click(timeout=1500)
            return True
    except Exception:
        pass
    # Fallback: direkt check()
    try:
        page.locator(f'[id="{radio_id}"]').first.check(timeout=1500, force=True)
        return True
    except Exception:
        return False


def _count_unfilled_required(page: Page) -> int:
    n = 0
    for f in _collect_visible_form_fields(page):
        if not f.get("required"):
            continue
        if f.get("tag") == "radio_group":
            # leer = kein checked Radio
            if not any(r.get("checked") for r in f.get("radios", [])):
                n += 1
            continue
        if not f.get("value"):
            n += 1
            continue
        if _is_select_unfilled_state(f):
            n += 1
    return n


_RANGE_RE = re.compile(r"(\d+)\s*[-–—to]+\s*(\d+)")
_PLUS_RE = re.compile(r"(\d+)\s*\+")
_SINGLE_NUM_RE = re.compile(r"^\s*(\d+)\s*$")


def _try_select_numeric_range(target: Locator, target_num: int) -> bool:
    """Bei Range-Dropdowns ('0–2', '3–5', '5+'): wähle die Range, in die target_num fällt."""
    try:
        options = target.locator("option")
        n = options.count()
        plus_match: Optional[str] = None
        plus_min = -1
        for j in range(n):
            text = (options.nth(j).inner_text() or "").strip()
            if not text:
                continue
            m = _RANGE_RE.search(text)
            if m:
                lo, hi = int(m.group(1)), int(m.group(2))
                if lo <= target_num <= hi:
                    target.select_option(label=text)
                    return True
                continue
            m = _PLUS_RE.search(text)
            if m:
                lo = int(m.group(1))
                if target_num >= lo and lo > plus_min:
                    plus_match = text
                    plus_min = lo
                continue
            m = _SINGLE_NUM_RE.search(text)
            if m and int(m.group(1)) == target_num:
                target.select_option(label=text)
                return True
        if plus_match:
            target.select_option(label=plus_match)
            return True
    except Exception:
        pass
    return False


def _select_dropdown(target: Locator, value) -> None:
    """Wählt Option. value kann str ODER list[str] sein (mehrere Synonyme).
    Probiert: 1) exakter Label-Match, 2) Substring-Match, 3) Numeric-Range-Match."""
    candidates = list(value) if isinstance(value, (list, tuple)) else [value]
    candidates = [str(c) for c in candidates if c]
    # 1) exakter Label-Match
    for v in candidates:
        try:
            target.select_option(label=v, timeout=1000)
            return
        except Exception:
            continue
    # 2) Substring-Match
    try:
        options = target.locator("option")
        opt_texts = []
        for j in range(options.count()):
            opt_texts.append((options.nth(j).inner_text() or "").strip())
        for v in candidates:
            v_lower = v.lower()
            for opt_text in opt_texts:
                if opt_text and v_lower in opt_text.lower():
                    target.select_option(label=opt_text)
                    return
    except Exception:
        pass
    # 3) Numeric-Range-Match (für Year-Range-Dropdowns wie "0–2 / 3–5 / 5+")
    for v in candidates:
        m = _SINGLE_NUM_RE.search(str(v))
        if m and _try_select_numeric_range(target, int(m.group(1))):
            return
    raise RuntimeError(f"Keine passende Option für {candidates!r} gefunden")


def uncheck_follow_company(page: Page) -> None:
    """Hakt die 'Folgen Sie {Firma}'-Checkbox aktiv aus, falls vorhanden.
    LinkedIn hides the checkbox via 'visually-hidden' — we click the label instead."""
    label = page.locator(C.FOLLOW_CHECKBOX_LABEL).first
    try:
        if not label.is_visible(timeout=150):
            return
    except PWTimeout:
        return
    target_id = label.get_attribute("for")
    if not target_id:
        return
    cb = page.locator(f'[id="{target_id}"]')
    if cb.count() == 0:
        return
    try:
        # is_checked() hat default-30s-timeout bei nicht-actionable Elementen — JS-Fallback.
        is_checked = cb.first.evaluate("el => el.checked")
        if is_checked:
            label.click(timeout=1500)
            log("✓ Follow-company checkbox unchecked")
    except Exception as e:
        log(f"  ! Follow-company checkbox: {e}")


_COLLECT_FIELDS_JS = r"""() => {
    function* deepAll(root, selector) {
        for (const el of root.querySelectorAll(selector)) yield el;
        for (const el of root.querySelectorAll('*')) {
            if (el.shadowRoot) yield* deepAll(el.shadowRoot, selector);
        }
    }
    function deepGetById(id) {
        if (!id) return null;
        const direct = document.getElementById(id);
        if (direct) return direct;
        function search(root) {
            if (root.getElementById) {
                const local = root.getElementById(id);
                if (local) return local;
            }
            for (const el of root.querySelectorAll('*')) {
                if (el.shadowRoot) {
                    const found = search(el.shadowRoot);
                    if (found) return found;
                }
            }
            return null;
        }
        return search(document);
    }
    function isVisible(el) {
        if (!el) return false;
        const r = el.getBoundingClientRect();
        if (r.width === 0 && r.height === 0) return false;
        const cs = window.getComputedStyle(el);
        if (cs.display === 'none' || cs.visibility === 'hidden' || cs.opacity === '0') return false;
        return true;
    }
    function findLabelForId(id) {
        if (!id) return null;
        const esc = (window.CSS && window.CSS.escape) ? window.CSS.escape(id) : id;
        for (const lbl of deepAll(document, `label[for="${esc}"]`)) {
            return lbl;
        }
        return null;
    }
    function findQuestionText(el) {
        // 1) fieldset → legend
        const fs = el.closest && el.closest('fieldset');
        if (fs) {
            const lg = fs.querySelector('legend');
            if (lg) {
                const t = (lg.innerText || '').trim();
                if (t) return t;
            }
        }
        // 2) Walk up DOM, check prev-siblings AT EACH LEVEL (starting from element itself)
        let curr = el;
        let hops = 0;
        while (curr && hops < 7) {
            let prev = curr.previousElementSibling;
            while (prev) {
                const txt = (prev.innerText || '').trim();
                if (txt && (txt.endsWith('?') || txt.endsWith('?*') || txt.endsWith('*'))) {
                    return txt;
                }
                prev = prev.previousElementSibling;
            }
            curr = curr.parentElement;
            hops++;
        }
        return '';
    }

    const out = [];
    // 1) Standard-Inputs über <label for=X>
    const handledIds = new Set();
    for (const lbl of deepAll(document, 'label')) {
        if (!isVisible(lbl)) continue;
        const text = (lbl.innerText || '').trim();
        if (!text) continue;
        const id = lbl.getAttribute('for');
        if (!id) continue;
        const inp = deepGetById(id);
        if (!inp || !isVisible(inp)) continue;
        const itype = (inp.type || '').toLowerCase();
        // Radios handhaben wir unten als Gruppe.
        if (itype === 'radio') continue;
        let selectedText = '';
        if (inp.tagName === 'SELECT' && inp.options && inp.options.length > 0 && inp.selectedIndex >= 0) {
            const opt = inp.options[inp.selectedIndex];
            if (opt) selectedText = opt.text || '';
        }
        handledIds.add(id);
        out.push({
            text: text,
            id: id,
            tag: inp.tagName.toLowerCase(),
            type: itype,
            value: inp.value || '',
            required: inp.required || inp.getAttribute('aria-required') === 'true' || text.endsWith('*'),
            selectedText: selectedText
        });
    }
    // 2) Radio-Button-Gruppen einsammeln
    // NOTE: LinkedIn hides radio inputs via 'visually-hidden' — check the label instead.
    const radioGroups = new Map();
    for (const r of deepAll(document, 'input[type="radio"]')) {
        const lbl = findLabelForId(r.id);
        // Sichtbarkeit über Label prüfen, da Input typisch visually-hidden ist.
        if (lbl) {
            if (!isVisible(lbl)) continue;
        } else if (!isVisible(r)) {
            continue;
        }
        const name = r.name || ('__noname_' + (r.id || Math.random()));
        if (!radioGroups.has(name)) radioGroups.set(name, []);
        const labelText = lbl ? (lbl.innerText || '').trim() : '';
        radioGroups.get(name).push({
            id: r.id || '',
            value: r.value || '',
            labelText: labelText,
            checked: !!r.checked
        });
    }
    for (const [name, options] of radioGroups) {
        if (options.length === 0) continue;
        const firstId = options[0].id;
        const firstEl = firstId ? deepGetById(firstId) : null;
        const question = firstEl ? findQuestionText(firstEl) : '';
        let required = false;
        for (const opt of options) {
            const r = opt.id ? deepGetById(opt.id) : null;
            if (r && (r.required || r.getAttribute('aria-required') === 'true')) {
                required = true; break;
            }
        }
        if (question.endsWith('*') || question.endsWith('?*')) required = true;
        const checkedOpt = options.find(o => o.checked);
        out.push({
            text: question || `(Radio-Gruppe: ${name})`,
            id: firstId,
            tag: 'radio_group',
            type: 'radio',
            value: checkedOpt ? checkedOpt.labelText : '',
            required: required,
            selectedText: '',
            radios: options
        });
    }
    return out;
}"""


def _collect_visible_form_fields(page: Page) -> list:
    """Sammelt alle sichtbaren Label/Input-Paare in einem einzigen Browser-Call —
    inkl. Shadow-DOM-Traversal (LinkedIns Easy-Apply-Modal liegt in #interop-outlet)."""
    try:
        return page.evaluate(_COLLECT_FIELDS_JS) or []
    except Exception as e:
        log(f"  ! Feldsammlung failed: {e}")
        return []


def _is_select_unfilled_state(field: dict) -> bool:
    if field.get("tag") != "select":
        return False
    text = (field.get("selectedText") or "").strip().lower()
    if not text:
        return True
    for placeholder in C.EMPTY_DROPDOWN_PLACEHOLDERS:
        if placeholder in text:
            return True
    return False


def brute_force_fill_required(page: Page, profile: dict, aggressive: bool = False) -> int:
    """Last resort: fills empty required fields with defensive defaults.
      - aggressive=False: nur Felder mit `required`-Flag.
      - aggressive=True: ALLE leeren Felder, unabhängig vom Required-Flag.
      - Numerisch / Text: profile.default_years_of_experience (= '5')
      - Select: 'Yes'/'Ja' first; otherwise first real option (Language: last = highest level)
    Returns: number of fields filled."""
    default_num = str(
        profile.get("default_years_of_experience") or profile.get("years_of_experience") or "5"
    )
    fields = _collect_visible_form_fields(page)
    n_filled = 0
    for f in fields:
        if not aggressive and not f.get("required"):
            continue
        if f.get("tag") == "radio_group":
            if any(r.get("checked") for r in f.get("radios", [])):
                continue
            if _check_radio_group(page, f, "Ja"):
                log(f"    · brute-fill radio → 'Ja' für '{f['text'][:40]}'")
                n_filled += 1
            continue
        if f.get("value") and not _is_select_unfilled_state(f):
            continue  # already filled
        target = page.locator(f'[id="{f["id"]}"]').first
        text_lower = f.get("text", "").lower()
        try:
            if f["tag"] == "select":
                try:
                    target.select_option(label="Yes", timeout=600)
                    log(f"    · brute-fill select → 'Yes' für '{f['text'][:40]}'")
                    n_filled += 1
                    continue
                except Exception:
                    pass
                try:
                    target.select_option(label="Ja", timeout=600)
                    log(f"    · brute-fill select → 'Ja' für '{f['text'][:40]}'")
                    n_filled += 1
                    continue
                except Exception:
                    pass
                opts = target.locator("option")
                n_opts = opts.count()
                texts: list[str] = []
                for j in range(n_opts):
                    texts.append((opts.nth(j).inner_text() or "").strip())
                real_options = [
                    t
                    for t in texts
                    if t and not any(p in t.lower() for p in C.EMPTY_DROPDOWN_PLACEHOLDERS)
                ]
                if not real_options:
                    continue
                is_language_q = any(
                    w in text_lower
                    for w in ("deutsch", "german", "englisch", "english", "language", "sprache")
                )
                pick = real_options[-1] if is_language_q else real_options[0]
                target.select_option(label=pick)
                log(f"    · brute-fill select → {pick!r} für '{f['text'][:40]}'")
                n_filled += 1
            else:
                target.fill(default_num)
                log(f"    · brute-fill input → {default_num!r} für '{f['text'][:40]}'")
                n_filled += 1
        except Exception as e:
            log(f"    ! brute-fill for '{f.get('text', '')[:40]}' failed: {e}")
    return n_filled


def has_unfilled_required(page: Page) -> bool:
    """Detect empty required fields via the pre-collected form state (1 roundtrip).
    Plus any validation alerts inside the modal."""
    for f in _collect_visible_form_fields(page):
        if not f.get("required"):
            continue
        if not f.get("value"):
            return True
        if _is_select_unfilled_state(f):
            return True
    # Validation errors in the modal
    try:
        if page.locator('[role="alert"]').count() > 0:
            for i in range(page.locator('[role="alert"]').count()):
                if page.locator('[role="alert"]').nth(i).is_visible(timeout=50):
                    return True
    except Exception:
        pass
    return False


def _is_button_actionable(page: Page, selector: str) -> bool:
    """True wenn ein Button matching selector visible UND enabled ist."""
    locs = page.locator(selector)
    n = locs.count()
    for i in range(n):
        btn = locs.nth(i)
        try:
            if not btn.is_visible(timeout=100):
                continue
            if btn.is_disabled(timeout=100):
                continue
            return True
        except Exception:
            continue
    return False


def click_first_visible(page: Page, selector: str) -> bool:
    """Clicks the first visible AND enabled button — skips disabled ones."""
    locs = page.locator(selector)
    n = locs.count()
    for i in range(n):
        btn = locs.nth(i)
        try:
            if not btn.is_visible(timeout=100):
                continue
            if btn.is_disabled(timeout=100):
                continue
            btn.scroll_into_view_if_needed(timeout=1500)
            btn.click(timeout=2000)
            human_pause()
            return True
        except Exception:
            continue
    return False


def discard_application(page: Page) -> None:
    """Schließt das Modal über das X + Bestätigung."""
    if not click_first_visible(page, C.MODAL_CLOSE_BTN):
        return
    deadline = time.time() + 3
    while time.time() < deadline:
        if click_first_visible(page, C.DISCARD_CONFIRM_BTN):
            return
        time.sleep(0.3)


# ─── Pro-Job-Flow ───────────────────────────────────────────────────────────


def apply_to_job(page: Page, url: str, profile: dict) -> Tuple[str, dict]:
    page.goto(url, wait_until="domcontentloaded", timeout=45000)
    page.wait_for_timeout(1500)

    meta = extract_job_meta(page)

    if already_applied(page):
        return "skip:already_applied", meta

    if not open_easy_apply(page):
        return "skip:no_easy_apply", meta

    def _save_diagnostic(name: str) -> None:
        try:
            shot = Path(C.LOG_FILE).parent / f"debug_{name}_{int(time.time())}.png"
            page.screenshot(path=str(shot))
            log(f"    · Diagnostic screenshot: {shot.name}")
        except Exception as e:
            log(f"    ! Screenshot failed: {e}")

    def _log_field_details() -> None:
        try:
            fields = _collect_visible_form_fields(page)
            for f in fields[:8]:
                t = f.get("text", "")[:60].replace("\n", " | ")
                log(
                    f"      Feld: tag={f.get('tag')} req={f.get('required')} "
                    f"val={f.get('value','')[:30]!r} sel={f.get('selectedText','')[:30]!r} | {t}"
                )
        except Exception:
            pass

    last_fingerprint = None
    no_progress_streak = 0
    for step in range(1, C.MAX_FORM_STEPS + 1):
        log(f"  · Step {step}")
        upload_cv_if_needed(page)
        n_total, n_required, n_filled, n_no_match = autofill_known_fields(page, profile)
        log(
            f"    · autofill: {n_total} fields, {n_required} required — {n_filled} filled, {n_no_match} no match"
        )

        # Log visible buttons (first 6) for diagnostics.
        try:
            visible_btns = []
            n_btn = page.locator("button").count()
            for j in range(min(n_btn, 40)):
                b = page.locator("button").nth(j)
                try:
                    if b.is_visible(timeout=60) and not b.is_disabled(timeout=60):
                        t = (b.inner_text(timeout=150) or "").strip().replace("\n", " ")[:40]
                        if t and t not in visible_btns:
                            visible_btns.append(t)
                except Exception:
                    continue
            log(f"    · visible buttons (enabled): {visible_btns[:6]}")
        except Exception:
            pass

        # Loop-Detection: gleiche Field-Signatur 2x in Folge → wir kommen nicht voran.
        fingerprint = (n_total, n_required)
        if fingerprint == last_fingerprint:
            no_progress_streak += 1
            if no_progress_streak >= 2:
                log("    ! No progress for 2 steps — dismissing modal.")
                _save_diagnostic("no_progress")
                _log_field_details()
                discard_application(page)
                return "error:no_progress", meta
        else:
            no_progress_streak = 0
        last_fingerprint = fingerprint
        uncheck_follow_company(page)

        # 1. Required fields still empty? → standard brute-force
        unfilled_count = _count_unfilled_required(page)
        if unfilled_count > 0:
            log(f"    · {unfilled_count} required fields still empty — running brute-force.")
            brute_force_fill_required(page, profile, aggressive=False)

        # 2. Which navigation buttons are actionable?
        submit_actionable = _is_button_actionable(page, C.SUBMIT_BTN)
        review_actionable = _is_button_actionable(page, C.REVIEW_BTN)
        next_actionable = _is_button_actionable(page, C.NEXT_BTN)

        # 3. If NO button is actionable: aggressive brute-force (incl. non-required fields)
        if not (submit_actionable or review_actionable or next_actionable):
            log(
                "    · All navigation buttons disabled → aggressive brute-force over all empty fields."
            )
            n_aggressive = brute_force_fill_required(page, profile, aggressive=True)
            log(f"    · aggressive brute-force: {n_aggressive} fields filled.")
            # Nochmal prüfen
            submit_actionable = _is_button_actionable(page, C.SUBMIT_BTN)
            review_actionable = _is_button_actionable(page, C.REVIEW_BTN)
            next_actionable = _is_button_actionable(page, C.NEXT_BTN)

        log(
            f"    · Buttons: submit={submit_actionable} review={review_actionable} next={next_actionable}"
        )

        # 4. Submit hat Vorrang: Single-Step oder finale Review-Page
        if submit_actionable:
            if C.DRY_RUN:
                log("    · Submit button detected → DRY_RUN: dismissing modal without clicking.")
                discard_application(page)
                return "dry_run:discarded", meta
            click_first_visible(page, C.SUBMIT_BTN)
            log("    · Submit clicked — waiting for confirmation …")
            confirmed = False
            try:
                page.get_by_text(
                    re.compile(
                        r"(Bewerbung gesendet|Bewerbung wurde|Application sent|Your application was sent)",
                        re.I,
                    )
                ).first.wait_for(state="visible", timeout=8000)
                confirmed = True
                log("    ✓ Application-sent toast detected.")
            except Exception:
                log("    ! No confirmation toast within 8s — status: submitted:unverified.")
                page.wait_for_timeout(2000)
            return ("submitted" if confirmed else "submitted:unverified"), meta

        # 5. Review (= German "Überprüfen") → click to navigate to the submit page
        if review_actionable:
            log("    · Review button clicked → next step (submit page).")
            click_first_visible(page, C.REVIEW_BTN)
            continue

        # 6. Next (= German "Weiter") → next step
        if next_actionable:
            log("    · Next button clicked → next step.")
            click_first_visible(page, C.NEXT_BTN)
            continue

        # 7. Nothing actionable even after aggressive brute-force
        try:
            n_buttons = page.locator("button").count()
            visible_btn_texts = []
            for j in range(min(n_buttons, 30)):
                b = page.locator("button").nth(j)
                try:
                    if b.is_visible(timeout=80):
                        t = (b.inner_text(timeout=200) or "").strip().replace("\n", " ")[:40]
                        if t:
                            visible_btn_texts.append(t)
                except Exception:
                    pass
            log(f"    Diagnostic — visible buttons: {visible_btn_texts}")
        except Exception:
            pass
        log("    ! No clickable Next/Review/Submit — dismissing modal.")
        _save_diagnostic("no_button")
        _log_field_details()
        discard_application(page)
        return "error:no_button", meta

    _save_diagnostic("max_steps")
    _log_field_details()
    discard_application(page)
    return "error:max_steps", meta


# ─── Main ───────────────────────────────────────────────────────────────────


def main() -> int:
    if not Path(C.STORAGE_STATE).exists():
        print(f"Kein {C.STORAGE_STATE} gefunden. Erst `python login.py` laufen lassen.")
        return 1

    profile = load_profile()
    file_urls = load_job_urls_from_file()
    sheets = SheetsClient()

    submissions_used = count_recent_submissions(window_hours=1)
    remaining = max(0, C.MAX_APPLICATIONS_PER_HOUR - submissions_used)
    log(
        f"Rate-Limit: {submissions_used}/{C.MAX_APPLICATIONS_PER_HOUR} "
        f"submitted in den letzten 60 Min — verbleibend: {remaining}"
    )
    if remaining == 0 and not C.DRY_RUN:
        log("Hourly limit reached. Exiting.")
        return 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=False)
        ctx = browser.new_context(storage_state=C.STORAGE_STATE, locale=C.LOCALE)
        page = ctx.new_page()

        if file_urls:
            log(f"Source: jobs.txt ({len(file_urls)} URLs)")
            urls = file_urls[: C.MAX_APPLICATIONS_PER_RUN]
        else:
            log("Source: LinkedIn search")
            urls = collect_job_urls_from_search(page, C.MAX_APPLICATIONS_PER_RUN)

        log(f"DRY_RUN={C.DRY_RUN} — {len(urls)} Jobs")

        for i, url in enumerate(urls, 1):
            if not C.DRY_RUN and count_recent_submissions(1) >= C.MAX_APPLICATIONS_PER_HOUR:
                log("⏸  Hourly limit reached — aborting.")
                break

            log(f"[{i}/{len(urls)}] {url}")
            try:
                status, meta = apply_to_job(page, url, profile)
            except Exception as e:
                status = f"error:{type(e).__name__}:{e}"
                meta = {"company": "", "title": "", "location": ""}
            log(f"  → {status}")

            if status == "submitted":
                sheets.append_application(
                    company=meta.get("company", ""),
                    title=meta.get("title", ""),
                    location=meta.get("location", ""),
                    job_url=url,
                    status=status,
                    phone=profile.get("phone", ""),
                    salary=profile.get("salary_expectation", ""),
                    cv=Path(C.CV_PATH).name,
                )

            human_pause()

        log("Done.")
        browser.close()
    return 0


if __name__ == "__main__":
    sys.exit(main())
