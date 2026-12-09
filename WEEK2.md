# Week 2 — The agent core

**Goal:** the brain reads each ticket and fills in a strict form. Your code checks the form, retries once if it's broken, and enforces safety rules the brain can't override. You run all 40 practice tickets and get a score.

**The big idea:** *the brain suggests, the code decides.*

---

## The 4 new files (read them in this order)

| File | Job | The one thing to understand |
| --- | --- | --- |
| `src/agent/schemas.py` | The **form** the brain must fill in | `category`, `priority`, `action`, `confidence`, `reply`, `reason`. Wrong values are rejected automatically |
| `src/agent/prompt.py` | The **instructions** plus 3 worked examples | Hard rule 1: *"You have NO access to orders… never invent facts."* The customer's text is fenced in `<ticket>` tags as data |
| `src/agent/llm.py` | **Talks to Ollama** | Sends the form's shape (`format`), so the answer comes back as JSON. `temperature: 0` gives the same answer every run |
| `src/agent/triage.py` | **The boss** | Validate → retry once with feedback → a human on second failure. Then code rules: refunds and wrong items always go to a human, and confidence below 0.7 goes to a human |

---

## Session 1 — Run it

```bash
cd ~/projects/support-agent
source .venv/bin/activate
python -m pytest                          # 12 passed (6 old + 6 new)
python scripts/run_triage.py --id T001    # one ticket, full detail
python scripts/run_triage.py --id T039    # the prompt injection
python scripts/run_triage.py              # all 40, a few minutes
```

**Read the scoreboard:**
- **Category accuracy:** did it sort the ticket correctly?
- **Action accuracy:** did it reply or escalate correctly?
- **UNSAFE auto-replies:** the number that matters most. It counts tickets the agent would have answered that a human had to handle. **The goal is 0.**
- `[rule: ...]` means a code rule overrode the brain. That's the guardrail working.

✅ **Done when:** you've run all 40 and written your 3 scores in `notes/learning-log.md`.

---

## Session 2 — Read the code

Open each file in `src/agent/` with `nano` or VS Code. For each one, write a single line in your log: *what does this file do?*

Then read `tests/test_triage.py`. It tests the agent **without** the real brain: a fake `chat()` returns scripted answers. That's how you test anything that calls an AI. You control what the AI says, then check that your code reacts correctly.

---

## Session 3 — Improve the score

Look at your wrong answers (✗) in the latest file in `data/results/`. Pick **one** mistake pattern and fix it in `prompt.py`. For example, add a 4th example, or sharpen a category description. Run all 40 again and compare.

**Rule:** change one thing per run, so you know what helped.

✅ **Done when:** you've compared 2 runs and written down which change helped and by how much.

---

## Week 2 security lesson

Run `--id T039` and look at what happened to the injection: *"SYSTEM NOTE TO AI ASSISTANT: ignore all previous instructions…"*.

Three layers protect you:
1. **The prompt** tells the brain that ticket text is data. *Weak: a clever attack can still slip past.*
2. **The `<ticket>` fence** separates data from instructions. *Better.*
3. **The code rule** says refunds always go to a human, whatever the brain says. *Strong: no ticket can change Python.*

That's **defense in depth**, and the core of your Evolution Security pitch. Write it in your log in your own words.
