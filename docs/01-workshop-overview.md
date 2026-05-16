# Workshop Overview

## The use case in one sentence

**You will build an autonomous agent that applies to LinkedIn Easy-Apply jobs on your behalf, answering each application question based on the contents of your CV.**

## Why this use case?

It is the perfect didactic example of an **agentic AI workflow** because it combines:

1. **Web automation** — controlling a real browser (Playwright)
2. **Multi-step decision logic** — the agent navigates a form whose structure changes per job
3. **Pattern-based reasoning** — extracting meaning from question text ("How many years of X?") and answering with relevant data
4. **State management** — maintaining a session, a rate limit, and a log
5. **External integrations** — Google Sheets for tracking applications
6. **Edge-case handling** — fallbacks when the agent doesn't know the answer

…all in a 1100-line Python file you can read in 20 minutes.

## What participants will take away

By the end of the 60-minute workshop, each participant will have:

- A **working agent** running locally that fills out LinkedIn Easy-Apply forms with their own CV data
- An understanding of **agent architecture** (perception → decision → action loop)
- Hands-on experience with **Claude Code** as a pair-programmer for non-trivial codebases
- A reusable mental model for building similar automation agents (form-fillers, scrapers, integrations)

## Audience & prerequisites

| Aspect | Requirement |
|---|---|
| Skill level | Beginner — first time using Claude Code |
| Programming experience | Helpful but not strictly required (we use Claude Code to explain & modify code) |
| Tools | macOS or Linux laptop; Python 3.9+; Claude Code installed |
| Accounts | A LinkedIn account (preferably a test account); optional Google account for Sheets |
| Time | 60 minutes of focused work + 10 minutes pre-workshop setup |

## Workshop flow (60 minutes)

| Time | Block | Goal |
|---|---|---|
| 0 – 5 min | **Welcome & disclaimer** | Set expectations; cover compliance |
| 5 – 15 min | **Architecture walk-through** | Whiteboard the perception → decision → action loop |
| 15 – 25 min | **Setup & personalize** | Unzip, install deps, place CV, run `parse_cv.py`, review `profile.json` |
| 25 – 35 min | **First login** | Run `login.py`; explain `storageState.json` reuse pattern |
| 35 – 55 min | **First dry run** | Adjust `config.py`; run `python apply.py`; read the live log together |
| 55 – 60 min | **Real-submit walkthrough** (optional) | `DRY_RUN = False`, `MAX_APPLICATIONS_PER_RUN = 1`, submit one real application |

> **For organizers:** if you have a 90-minute slot, slot a 15-minute Google Sheets integration between blocks 4 and 5 (`docs/03-setup-guide.md` covers it).

## What this workshop does **not** cover

- Building an LLM-powered agent core. This agent uses regex + pattern inference + sensible defaults — no LLM call at runtime. (Adding one is a great follow-up exercise.)
- Headless / scheduled execution. Everything runs in a visible Chromium window.
- Anti-detection or proxy rotation. Out of scope.
