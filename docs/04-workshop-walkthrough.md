# Workshop Walkthrough — 60 minutes live

This is the script for the **live, instructor-led 60-minute session**. Every block contains the exact Claude Code prompt that participants can paste — Claude Code does the heavy lifting; participants observe and learn.

> **Workshop assumptions**
> - 10 participants on macOS or Linux, with Claude Code already installed
> - The ZIP has been extracted to `~/linkedin-easy-apply-agent-workshop/`
> - Participants have placed their own CV at `agent/cv/your_cv.pdf`
> - Compliance disclaimer has been shown on the first slide

---

## 0:00 – 0:05 · Welcome & disclaimer (5 min)

Show this slide:

> **Compliance reminder.** LinkedIn's Terms of Service prohibit automated interaction with the platform. Today we use this agent on **a throwaway / test account** OR **with explicit permission**. The goal of the session is to **learn agent architecture**, not to mass-spam applications. Account suspension is a real risk. You take responsibility for using this tool.

Brief Q&A. Continue.

---

## 0:05 – 0:15 · Architecture overview (10 min)

Open [`docs/02-architecture.md`](02-architecture.md) on a shared screen and walk through:

1. The perception → decision → action loop
2. The four code components (`config.py`, `apply.py`, `login.py`, `sheets.py`)
3. The three-layer field-answering pipeline (pattern inference → direct mapping → brute-force)
4. The Shadow-DOM trick — *"this is why LinkedIn was annoying to automate until recently"*
5. The rate limiter

**Instructor tip:** Open `agent/apply.py` in Claude Code and ask the participants to follow along. Drop these prompts into Claude Code to make the architecture come alive:

> *In `apply.py`, find the function `apply_to_job`. Explain its main loop in three sentences.*

> *In `apply.py`, find `infer_answer`. Walk me through the three question categories it handles, with one example each.*

---

## 0:15 – 0:25 · Setup & personalize (10 min)

**Step A — open the project**

```bash
cd ~/linkedin-easy-apply-agent-workshop/agent
code .                    # or: claude
```

**Step B — install dependencies** (paste into Claude Code if anyone gets stuck):

> *Install all Python dependencies from `requirements.txt`. Use a virtualenv. Tell me what to do step by step.*

**Step C — parse your CV**

```bash
source .venv/bin/activate
python parse_cv.py
```

It prints which fields it auto-filled. Now ask Claude Code:

> *Open `profile.json`. Explain every field in one short line. Then suggest sensible values for the fields the CV parser couldn't fill (salary, notice period, language proficiency, skills_known, skills_years).*

Participants accept Claude Code's suggestions or tweak them.

---

## 0:25 – 0:35 · LinkedIn login (10 min)

```bash
python login.py
```

While the browsers open, give the conceptual explanation:

> *Why don't we automate the login itself?* — Logins trigger 2FA, captcha, "unusual activity" flags. A manual login is safer and faster. The `storageState.json` we save reuses the session for weeks.

When everyone is back at their terminal:

```bash
ls -la storageState.json   # should exist now, ~10–20 KB
```

> **Instructor:** If a participant's `storageState.json` is missing, ask Claude Code:
> *My `python login.py` did not produce `storageState.json`. Help me debug.*

---

## 0:35 – 0:55 · First dry run (20 min)

**Step A — adjust the search**

Open `config.py`. Ask Claude Code:

> *In `config.py`, change `SEARCH_KEYWORDS`, `SEARCH_LOCATION`, and `SEARCH_DISTANCE` so I search for `Software Engineer` jobs in `Berlin` within 50 km.*

(Or whatever role / city the participant wants.)

**Step B — run the agent**

```bash
python apply.py
```

Two Chromium windows worth of action. While it runs, narrate what's happening:

- The search URL contains `f_AL=true` — that's LinkedIn's Easy Apply filter
- The Apply button is an `<a>` with `aria-label="Mit LinkedIn für diesen Job bewerben"` — Playwright finds it via this aria-label, not via the CSS class (which is now a hashed name)
- "autofill: 4 fields, 3 required — 4 filled, 0 no match" → all required fields were answered by pattern inference or direct mapping
- "Submit button detected → DRY_RUN: dismissing modal without clicking" → success

**Step C — read the log together**

```bash
cat applications.log
```

Open the log in Claude Code:

> *Open `applications.log`. Summarize what happened during the last run. Did every job reach the submit page? Were there any errors?*

**Step D — diagnose a failure (if any)**

If any job ends with `error:no_progress`:

```bash
open debug_no_progress_*.png    # macOS — opens the diagnostic screenshot
```

Paste the screenshot into Claude Code:

> *Here is a screenshot of where my agent got stuck. Look at the modal and tell me which field type the agent missed.*

---

## 0:55 – 1:00 · Real submission walkthrough (5 min)

**This is optional and per-participant choice.** Real submissions cannot be undone.

If a participant wants to submit one real application:

> *In `config.py`, set `DRY_RUN = False` and `MAX_APPLICATIONS_PER_RUN = 1`.*

Then re-run `python apply.py`. Watch the agent click "Bewerbung senden" and wait for the confirmation toast.

Verify in LinkedIn under **"Jobs → My jobs → Applied"**. The application is there.

If Google Sheets is configured, the new row should also be visible.

---

## Closing

- Each participant has their own working agent personalized to their CV.
- They know how to read agent logs, debug with screenshots, and modify behavior via Claude Code.
- The Sheets integration is left as homework — see [`docs/03-setup-guide.md`](03-setup-guide.md) section 8.
- Reinforce the compliance message one final time.

## Recommended follow-up exercises

1. **Replace the brute-force fallback with an LLM.** Currently the agent answers unknown questions with default `"5"` / `"Yes"`. Wire in a Claude API call so it can read the question + the CV PDF and produce a more accurate answer. (15–30 min.)
2. **Add a job-relevance filter.** Before applying, ask an LLM whether the job description matches the candidate's CV; skip if not.
3. **Schedule the agent.** Run `apply.py` from a cron job every morning, respecting the rate limit.
4. **Add salary parsing.** Extract the salary range from each job description; only apply if it meets `salary_expectation`.
