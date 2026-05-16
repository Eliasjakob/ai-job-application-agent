# LinkedIn Easy Apply Agent

> Autonomous Python agent that applies to LinkedIn "Easy Apply" jobs on your behalf, answering each form question based on the contents of your CV.

<!-- BADGES — replace Eliasjakob with your actual GitHub handle after first push -->
[![CI](https://github.com/Eliasjakob/ai-job-application-agent/actions/workflows/ci.yml/badge.svg)](https://github.com/Eliasjakob/ai-job-application-agent/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.9%20%7C%203.10%20%7C%203.11%20%7C%203.12-blue.svg)](https://www.python.org/)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)
[![Ruff](https://img.shields.io/badge/lint-ruff-orange.svg)](https://github.com/astral-sh/ruff)

---

> ## ⚠️ Compliance disclaimer — read this first
> Automated interaction with LinkedIn is **explicitly prohibited** by LinkedIn's User Agreement. Running this agent on a real LinkedIn account can lead to account restrictions or permanent suspension.
>
> This project is published as **educational reference material** to teach agent-development patterns. Use it on a throwaway account or with explicit permission. You take full responsibility for compliance.
>
> Full disclaimer: [`docs/05-compliance-disclaimer.md`](docs/05-compliance-disclaimer.md).

---

## What is this?

A working Python agent — built with **Playwright** — that demonstrates a real
end-to-end **agentic AI workflow**:

1. **Searches** LinkedIn for jobs matching your keywords, location, and radius
   (filtered to Easy Apply only).
2. **Opens** each job and fills out the application modal automatically —
   contact info, CV upload, multi-step forms.
3. **Reads** each question, identifies its category (years of experience,
   language proficiency, yes/no skill check, …), and answers based on
   your CV data — using pattern inference + token-based skill matching.
4. **Handles** every field type: text inputs, dropdowns, radio buttons,
   checkboxes, multi-line forms, and the "follow company" checkbox.
5. **Navigates** multi-step modals and detects the final submit page.
6. **Logs** every submitted application to a Google Sheet (optional).
7. **Respects** a rate limit of 5 applications per 60 minutes (rolling window).

The codebase ships with a **complete 60-minute workshop** to rebuild the agent
from scratch using Claude Code — see [Workshop Edition](#workshop-edition) below.

## Features

- 🎯 **Pattern-based answer inference** — three categories of question recognition (experience years, language proficiency, yes/no skills) plus 40+ direct label mappings.
- 🔍 **Shadow-DOM-aware** — collects all form fields in a single JS roundtrip, including LinkedIn's modal which lives inside an open Shadow Root.
- 🎲 **Defensive defaults** — when a question can't be answered, the agent fills in a sensible default (e.g. `"5"` years for unknown skills, `"Yes"` for unknown yes/no) rather than pausing or hanging.
- 🔁 **Loop detection** — if a page does not progress for two consecutive iterations (typical LinkedIn validation deadlock), the agent dismisses the modal and saves a diagnostic screenshot.
- 📊 **Google Sheets integration** — service-account-based, one row per submitted application.
- 🚦 **Rate limit** — never exceeds 5 submissions per rolling 60-minute window, parsed from the local log file.
- 🧪 **28 unit tests** — covering the pure-logic functions (`infer_answer`, `label_to_key`, `_tokens`, `_lookup_skill_years`) — run without a browser or LinkedIn account.
- 🧰 **CI pipeline** — Python 3.9–3.12, ruff lint, black format check, pytest.
- 📚 **Workshop materials** — 7 documentation files covering architecture, setup, walkthrough, compliance, and troubleshooting.

## Architecture at a glance

```
   ┌─────────┐   ┌─────────┐   ┌────────┐   ┌────────┐
   │ PERCEIVE│ → │ DECIDE  │ → │  ACT   │ → │  LOG   │
   │  (DOM)  │   │ (logic) │   │ (fill, │   │ (file +│
   │         │   │         │   │ click) │   │  sheet)│
   └─────────┘   └─────────┘   └────────┘   └────────┘
        ↑                                       │
        └──────── observe new state ────────────┘
```

The agent runs this loop **per step** of every Easy Apply modal — until the
**Submit** button becomes the only enabled action, at which point it either
clicks (real run) or dismisses (dry run).

Full architectural deep-dive: [`docs/02-architecture.md`](docs/02-architecture.md).

## Tech stack

- **Python 3.9+** with `from __future__ import annotations` for type hints
- **Playwright** for browser automation (Chromium, real fingerprint, no headless)
- **pypdf** for CV parsing
- **gspread + google-auth** for the Google Sheets writer
- **pytest** for unit tests
- **ruff + black** for code quality

## Quick start

```bash
# 1. Clone and install
git clone https://github.com/Eliasjakob/ai-job-application-agent.git
cd ai-job-application-agent/agent

python3 -m venv .venv
source .venv/bin/activate           # macOS / Linux
pip install -r requirements.txt
playwright install chromium

# 2. Place your CV
cp /path/to/your_cv.pdf cv/your_cv.pdf

# 3. Pre-fill profile.json from your CV, then review it manually
python parse_cv.py

# 4. One-time LinkedIn login (saves session for weeks)
python login.py

# 5. Adjust your search in config.py, then dry run
python apply.py
```

When the dry run looks good, set `DRY_RUN = False` in `config.py` and the
agent will submit real applications.

For full step-by-step setup including Google Sheets integration: [`docs/03-setup-guide.md`](docs/03-setup-guide.md).

## Workshop edition

This repo doubles as a **60-minute, beginner-friendly workshop** to rebuild
the agent from scratch with Claude Code. Everything you need:

| File | What it is |
|---|---|
| [`docs/01-workshop-overview.md`](docs/01-workshop-overview.md) | The use case, audience, schedule |
| [`docs/02-architecture.md`](docs/02-architecture.md) | Technical deep-dive — components, data flow |
| [`docs/03-setup-guide.md`](docs/03-setup-guide.md) | Step-by-step installation + first run |
| [`docs/04-workshop-walkthrough.md`](docs/04-workshop-walkthrough.md) | Live 60-min script with Claude Code prompts |
| [`docs/05-compliance-disclaimer.md`](docs/05-compliance-disclaimer.md) | LinkedIn ToS, ethical use |
| [`docs/06-troubleshooting.md`](docs/06-troubleshooting.md) | Common errors and fixes |
| [`docs/workshop-prompts.md`](docs/workshop-prompts.md) | Slide-ready prompts to build from scratch |

## Project structure

```
ai-job-application-agent/
├── agent/                  Python package — the agent itself
│   ├── apply.py            main orchestration (~1100 lines, well commented)
│   ├── config.py           all settings + selectors + label mappings
│   ├── login.py            one-time interactive login
│   ├── sheets.py           Google Sheets writer (service-account based)
│   ├── parse_cv.py         CV → profile.json prefill (pypdf)
│   ├── profile.json        your personal data (placeholder values)
│   ├── jobs.txt            optional explicit job-URL list
│   ├── requirements.txt
│   └── cv/                 your CV goes here
├── tests/                  28 unit tests (no browser required)
├── docs/                   7 workshop / reference docs
├── .github/                CI workflow, issue/PR templates, dependabot
├── pyproject.toml          ruff + black + pytest config
├── LICENSE                 MIT
├── CONTRIBUTING.md
├── SECURITY.md
└── README.md               you are here
```

## Why this project?

Built as the **showcase use case for an Agentic AI workshop**, this repo
demonstrates the patterns that recur in every web-automation agent:

1. **Authentication once, session reuse forever.** (`login.py` → `storageState.json`)
2. **Configuration over hardcoding.** All knobs, selectors, and mappings live in `config.py`.
3. **One-roundtrip perception.** The form-collection JS is a single `page.evaluate()` call that walks open Shadow DOMs.
4. **Three-layer decision logic.** Pattern inference → direct mapping → brute-force defaults.
5. **Robust navigation.** Buttons matched by visibility + actionable state; loop detection prevents hangs.
6. **Observable execution.** Every step is logged; failures save diagnostic screenshots.
7. **Quality gates.** Unit tests on the pure logic + linting + format checks in CI.

These patterns transfer directly to any agent you build for any platform — internal job boards, CMS form fillers, scrapers, integration testers, etc.

## Contributing

See [`CONTRIBUTING.md`](CONTRIBUTING.md). Bug reports and PRs welcome — especially for new question-pattern recognizers and LinkedIn UI updates.

## License

[MIT](LICENSE) — with an educational-use notice. See the LICENSE file for details.

---

Built by [Elias Mahesh Jakob](https://github.com/Eliasjakob) as part of an Agentic AI workshop curriculum.
