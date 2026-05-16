# Contributing

Thanks for your interest! Contributions are welcome — bug reports, feature ideas, documentation improvements, and code.

## Quick start (local development)

```bash
git clone https://github.com/<your-username>/linkedin-easy-apply-agent.git
cd linkedin-easy-apply-agent
python3 -m venv .venv
source .venv/bin/activate
pip install -r agent/requirements.txt
pip install -e ".[dev]"   # installs pytest, ruff, black
```

## Running the test suite

```bash
pytest tests/ -v
```

All 28 unit tests should pass. The tests cover pure-logic functions
(`infer_answer`, `label_to_key`, `_tokens`, `_lookup_skill_years`) and do
**not** require a real browser, LinkedIn account, or playwright browser
binaries.

## Linting and formatting

```bash
ruff check .          # static analysis
ruff check --fix .    # auto-fix what's fixable
black .               # format
```

Both `ruff` and `black` run in CI. PRs with format violations will not be merged.

## Branching and PRs

- Fork the repo on GitHub.
- Create a feature branch: `git checkout -b feature/your-idea`.
- Commit in small, well-described steps. Prefix commits with `feat:`, `fix:`, `docs:`, `test:`, `refactor:`, or `chore:` (Conventional Commits style).
- Open a PR against `main`. Fill out the PR template.

## What we are looking for

- **Bug fixes** for LinkedIn UI changes (selectors, modal flow). Please attach a screenshot.
- **New question-pattern recognizers** in `infer_answer`. Add test cases alongside.
- **Documentation improvements**, especially the workshop materials in `docs/`.
- **Robustness** improvements in field collection, autofill, brute-force fallback, loop detection.

## What we are NOT looking for

- Features that scale beyond the rate limit (`MAX_APPLICATIONS_PER_HOUR = 5`).
- Anti-detection techniques (proxies, fingerprint spoofing). Out of scope and against the project's educational ethos.
- LLM-based answering that bypasses the manual review step **silently** (LLM additions are welcome — but a clear opt-in toggle is required).

## Security disclosures

If you find a security issue, **do not open a public issue**. See [`SECURITY.md`](SECURITY.md).

## Compliance

By contributing, you confirm you have read and understand
[`docs/05-compliance-disclaimer.md`](docs/05-compliance-disclaimer.md) — this
project is published for educational purposes and using it against LinkedIn's
Terms of Service is at your own risk.
