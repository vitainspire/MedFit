# Work summary, 18 November 2026

## In short

- **The colleague's patient API is now on Render.** We checked it: every
  endpoint we use works and returns the same data as before. Only our
  settings file needs the new address.
- **The agent now uses Claude (Anthropic) instead of OpenRouter**, and the
  AI provider can now be changed from the settings file alone (e.g. Claude
  or OpenAI), with no code change. Every AI call is still recorded in
  LangSmith.
  - **Blocked:** our Anthropic API key isn't linked to a workspace, so
    Anthropic refuses every call. Until that is fixed, plans are drafted by
    our rules alone.
- **New condition: thyroid.** It is the third most common condition in the
  clinic, after BP and diabetes. Until today, every thyroid patient was sent
  to a doctor. We researched it from published trials and guidelines, then
  built it: new conditions, wordings, safety rules and research lines.
- **390 automatic tests pass** (368 yesterday, plus 22 new for thyroid).
  Nothing is committed yet.

As always, **nothing reaches a patient until a doctor approves the plan**.
All new values are POC values from the research ("not clinically reviewed").

## 1. The patient API on Render

The colleague moved her Patient Intelligence API from her own computer (a
temporary link that changed on every restart) to Render:
`https://ocr-gzwg.onrender.com`.

**What we checked** (reading only; no patient details printed):

| Endpoint | What we use it for | Result |
|---|---|---|
| `/health` | Is it up? | Works |
| `/doctors` | The doctor list | Works; **now includes doctor names** (we showed IDs before) |
| `/doctors/{id}/patients` | A doctor's patients | Works, same fields |
| `/patients/{id}/summary` | The patient's record: vitals, conditions, flags | Works, exactly the same fields as before |
| `/patients/{id}/timeline` | Complaints, diagnoses, medicines per visit | Works, same format |
| `/patients/{id}/demographics` | Age and sex | Works |
| Security | | A missing or wrong key is refused |

We also ran two real patients' data through our own code: complaints,
diagnoses, medicines, vitals, BMI and flags all came out correctly.

**Note:** the first call after a quiet period took about 33 seconds (Render
waking the server up), then about 1 second. Our app waits long enough.

**To do:** put the new address in `backend/.env` (`PATIENT_API_URL`).

## 2. The AI model: from OpenRouter to Anthropic

| | Before | Now |
|---|---|---|
| Provider | OpenRouter | Anthropic (Claude) |
| Model | gpt-4o-mini, written in the code | `LLM_MODEL` in `backend/.env` as `provider:model` (set to `anthropic:claude-haiku-5-5`); no model name in the code |
| How it's called | LangChain `langchain-openai` (OpenAI-style only) | LangChain `init_chat_model`: any provider LangChain supports; switching is a `.env` change plus that provider's key |
| Tracing | LangSmith | LangSmith, unchanged |

- All AI calls now go through one file (`backend/agent/llm.py`): the doctor
  chat, the assessment and the plan draft.
- Optional settings: `LLM_EFFORT` (how much the model thinks) and
  `ANTHROPIC_WORKSPACE_ID` (see below).
- If the AI fails for any reason, the rules still draft a safe plan, as
  before.

**Blocked: the API key.** Our first real test was refused by Anthropic:
*"This API key is not scoped to a workspace."* Requested from the manager:
either the **workspace ID** (starts with `wrkspc_`) or a **new key created
inside the workspace**. The code is ready for either.

## 3. Research: thyroid

Full write-up with all sources: `research/THYROID.md`.

### Why thyroid

- **Third most common recorded condition** in the clinic: hypothyroidism
  (underactive) 30 patients and hyperthyroidism (overactive) 18, after
  hypertension (372) and diabetes (174).
- **About 1 adult in 10 in India** has an underactive thyroid (study in 8
  Indian cities, 5,360 adults).
- **Every thyroid patient went to a doctor** in our app, because we had no
  rules for it. It was the most common item the AI flagged as "not in our
  exercise list".

### What the research says

| | Underactive thyroid (on treatment) | Overactive thyroid (not yet controlled) |
|---|---|---|
| Is exercise safe? | **Yes.** No source limits any exercise | **Not strenuous exercise.** A doctor decides |
| Does it help? | **Yes.** In a trial of 60 women on treatment, walking and/or strength exercise 3 days a week for 12 weeks improved fitness, blood fats and quality of life; walking + strength together helped most | No trial of exercise while it is uncontrolled |
| Main problems | Tiredness, muscle cramps, stiff joints, hand tingling (carpal tunnel) | Fast or irregular heartbeat, heart failure, weak muscles, weaker bones |
| After treatment | Symptoms ease with treatment | Heart and bones mostly recover once controlled |

**Main sources:** a randomised trial of 60 women on levothyroxine (Ahmad
2023); a randomised trial in subclinical hypothyroidism (Werneck 2018); the
American Thyroid Association guideline (2016); a meta-analysis on bones and
fractures (Vestergaard 2003); heart reviews (Kahaly 1998, 2000); the Indian
prevalence study (Unnikrishnan 2013); NHS, Mayo Clinic and American Thyroid
Association patient pages. 16 sources in all, listed in the research doc.

**Limits:** the trials are small and in women only. The American Thyroid
Association guideline is behind a paywall: its "resting pulse above 90" line
comes from summaries and should be checked against the original.

## 4. What we built for thyroid

### 4a. Two new conditions

| Condition | Who decides the plan | Advice given to the patient |
|---|---|---|
| **Underactive thyroid** (`hypothyroid`) | The AI drafts it, a doctor approves | Start gently and build up slowly; warm up first; some muscle ache that settles by the next day is fine; stop and tell the doctor about a racing heartbeat, chest pain or tingling in the hands |
| **Overactive thyroid** (`hyperthyroid`) | **A doctor writes the plan** | (For the doctor: once controlled, walking and light strength first; weight-bearing and balance help the bones) |

### 4b. Recognising thyroid in the records

23 wordings (aliases) replace the 5 that sent every thyroid patient to a
doctor:

| Recognised as | Wordings |
|---|---|
| Underactive | hypothyroidism, hypothyroid, hypo thyroid, subclinical hypothyroidism, Hashimoto |
| Overactive | hyperthyroidism, hyperthyroid, thyrotoxicosis, Graves disease, toxic goitre |
| Type not recorded | thyroid, goitre, thyroiditis, thyroid nodule (and "thyroid" in the health questionnaire) |

**When the type isn't recorded** (just "thyroid"), the rules decide:

| What the record shows | Result |
|---|---|
| Any wording that says overactive (or a medicine for it, quoted by the AI) | Overactive: a doctor writes the plan |
| Latest resting pulse 90/min or above (last 30 days) | Possibly overactive: a doctor writes the plan |
| Neither | Treated as underactive, shown to the doctor as "type not recorded; treated as underactive" |
| Both underactive and overactive found | Overactive (the stricter one wins) |

### 4c. Safety grid: underactive thyroid × all 33 exercises

| Verdict | Exercises |
|---|---|
| **Safe** (28) | Walking, Marching on the Spot, Sit to Stand, Wall Push-up, Mini Squat, Calf Raise, Side Leg Raise, Seated Knee Straightening, Standing on One Leg, Heel-to-Toe Walk, Slow Breathing, Wall Pelvic Tilt, Seated Marching, Belly Breathing, Wall Calf Stretch, Chair Hamstring Stretch, Shoulder Circles, Ankle Circles, Seated Side Stretch, Seated Hamstring Stretch, Side-Lying Thigh Stretch, Chin Tuck, Pursed-lip Breathing, Wrist Circles, and the 4 hand exercises |
| **With caution** (5) | Glute Bridge, Dead Bug, Neck Hold, Wall Sit: *"don't hold your breath"* (BP can run higher until treated). Running: *"only once walking feels easy; walk instead on tired or crampy days"* |
| **Avoid** | None |

**Order of usefulness** (from the trials): walking first, then strength,
balance, breathing.

**Example plan** for underactive thyroid alone: Walking, Sit to Stand, Wall
Push-up, Standing on One Leg, Slow Breathing.

Overactive thyroid has no grid rows: a doctor always writes that plan.

### 4d. "Why this exercise" lines for the doctor

6 research lines (from the 2023 trial) shown under Walking, Marching on the
Spot, Sit to Stand, Wall Push-up, Mini Squat and Calf Raise. For example:
*"in women with an underactive thyroid on treatment, walking-type training
3 days a week for 12 weeks improved fitness, blood fats and physical
quality of life"*.

### 4e. Not needed

No new exercises (our 33 cover what the trials used), no new reading rules
(the existing resting-pulse rules apply), no new warning signs
("palpitations" is already one).

## 5. What this changes for test patients

| Patient | Before today | Now |
|---|---|---|
| 00d6acb5 (thyroid only) | Doctor: "thyroid not in our list" | Underactive thyroid: can get an AI draft |
| 0b84894f (recorded overactive, diagnoses say underactive; heart disease, BP) | Doctor | Still doctor (heart condition; overactive wins) |
| Patients with "HT with DM with hypothyroidism" | Doctor (because of thyroid) | Decided by their BP, diabetes and other conditions |

## Checks

- **390 automatic tests pass** (22 new for thyroid).
- All checks on the API and our temporary database only **read** data.
- **Not yet live:** the backend must restart (or we push, and Render
  restarts) to load today's changes. Not committed yet.

## Decisions today

| Decision | Why |
|---|---|
| Choose the model with LangChain's `init_chat_model` (`provider:model` in `.env`) | Switch provider (Claude, OpenAI, ...) without code changes; keeps LangSmith tracing of every AI call |
| Model name only in `.env` | Change the model without touching the code |
| Underactive thyroid: the AI may draft; overactive: always a doctor | Research: safe and helpful when treated; risky when uncontrolled, and we can't see thyroid blood tests |
| A bare "thyroid" is treated as underactive unless the pulse is 90+ | Underactive is far more common; the pulse check catches overactive signs |

## Waiting on

- **From the manager:** the Anthropic workspace ID or a workspace key.
- **From the doctor** (5 questions in `research/THYROID.md`): is a treated
  underactive thyroid OK for an AI draft; a TSH cut-off if we read lab
  reports later; whether overactive should always need a doctor; whether
  "thyroid, type not recorded = underactive unless pulse 90+" is
  acceptable; hand tingling with thyroid.

## Next

1. Put the Render address in `.env`; add the Anthropic workspace ID or key
   when it arrives.
2. Restart, then test 00d6acb5 and 0b84894f; retest the dashboard patients
   (#30–#33) with Claude.
3. Commit today's and yesterday's work.
