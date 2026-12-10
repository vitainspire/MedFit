# Pending changes: options to decide

Changes we found while testing on 16 November 2026 but have **not** made yet.
Each has the problem, the options, and what we recommend. Pick one, then we
build it. Results per patient are in `TESTING_CHECKLIST.md` ("Round 2
results").

## 0. The "why" under each exercise (17 Nov, in progress)

Built today (plan C: the AI writes each reason, our research is its only
source of facts). Seven open points to decide: see `EXERCISE_WHY_NOTES.md`,
section "What still needs correcting".

## 1. Drafts pick exercises the patient doesn't need · **BUILT 16 Nov (B + D)**

**Built:** every draft is now walking first, then leg strength, upper-body
strength, balance, and breathing last (cool-down); each slot's best-ranked
allowed exercise, "safe" or "modify" alike. The AI chooses among each slot's
best 3. 6959e408's rules draft is now Walking, Sit to Stand, Wall Push-up,
Standing on One Leg, Slow Breathing. To retest on screen: the patients who
got AI drafts (6959e408 and the AI-draft patients in `TESTING_CHECKLIST.md`).
Known effect: plans look more alike across patients (e.g. Wall Push-up is
the only upper-body strength exercise); option C (body-part tags) or more
exercises would add variety later.

**Seen:** 6959e408 (57 M, BP, BMI 31.2) got Seated Knee Straightening and Chin
Tuck, with no knee or neck problem. Wall Push-up and Sit to Stand (backed by
the BP research) were left out. Same as `KNOWN_ISSUES.md` #10 ("drafts vary
little").

**Why:**
- The allowed list is ordered most useful first for the patient's
  conditions, but the AI isn't told that. It picks by "problem and body
  area", and his body area was "general".
- Sit to Stand is "modify" for overweight (note: "use a sturdy chair with
  armrests"). Every "modify" exercise is placed behind every "safe" one, so
  it was 20th of 22.
- Nothing asks for a balanced plan (walking, strength, breathing, balance).

**Options:**

| | What | Effort | Notes |
|---|---|---|---|
| A | One line in the AI's instructions: "the list is ordered most useful first; prefer the top ones unless the problem or body area points elsewhere" | Small | Still the model's choice |
| B | A balanced mix in code: walking first, then 1 breathing, 2 strength (one upper body, one lower body), 1 balance or mobility, each the top-ranked allowed exercise of its type. The AI only orders them and explains | Medium | `EXERCISE_FIT_TRACKER.md` step 5 (planned anyway). Same result every time |
| C | A body-part tag per exercise (knee, neck, hip…) in `data/activity_taxonomy.csv`; offer them only when the patient has that problem, or rank them lower | Data work on 27 exercises | Better after doctors' edits show which exercises they remove (`/review-summary`) |
| D | A mild "modify" note keeps the exercise's rank (shown to the doctor as a caution) instead of moving it behind every "safe" one | One-line rule change | Open decision in `EXERCISE_FIT_TRACKER.md` |

**Recommended: B with D.** For 6959e408 that would give Walking, Slow
Breathing, Wall Push-up, Calf Raise or Sit to Stand, Standing on One Leg.

## 2. The "no BP medicine" flag is hidden

**Seen:** 6959e408's BP medicines (Amlodipine, Telmisartan) were last
prescribed on 6 Aug; since then BP 150/93 (29 Aug) and 130/90 (17 Sep). The
colleague's flag "No Hypertension medicine prescribed since #13" is marked
`kind: medication`, and we leave all medicine flags out of the assessment's
"Clinic flag:" lines. The doctor only sees it in the side panel.

**Why it matters:** the other medicine flags are prescribing checks (NSAIDs,
duplicates), which we keep out on purpose. This one says the BP is
untreated, which matters before exercise.

**Options:**
- A. Keep dropping medicine flags, but always show the "no … medicine
  prescribed since" ones (a treatment gap). Small code change.
- B. Leave as is: the doctor has the side panel.

**Recommended: A.** It doesn't change any rule or the plan; it only shows
one more line to the doctor.

## 3. Questions waiting for the doctors

Already written in `QUESTIONS_FOR_DOCTOR.md`; listed here so they're in one
place:
- **Medicines window** (section 2, question 6): 90 days from the
  prescription for every medicine, or longer for diabetes and BP medicines?
  Example 016e4c77.
- **Old high readings** (section 2, question 2): an old normal reading no
  longer means "under control" (done 16 Nov). Should an old **high**
  reading also stop counting? (Today it still sends the patient to a doctor.)
- **BMI cut-off** (1a): 30 (WHO) or 25 (Asian Indian)? Example 016e4c77
  (BMI 27.4).
- **Blurred vision with diabetes** (section 4): should it stop an AI draft,
  or stay a concern? Example bd8b445c.

## 4. Known model limits (left as is)

The AI (gpt-4o-mini at the time; Claude since 2026-11-18) doesn't always follow its instructions. Accepted for
now; a stronger model (`LLM_MODEL` in `.env`) could be tried on a few
patients to compare cost and quality.
- Its concerns repeat the colleague's clinic flags in other words.
- Its summary line sometimes adds things not in the diagnoses ("high
  cholesterol" from triglycerides, "elevated blood pressure" from 122/62).
- It wrote "risk of low sugar" for Metformin (on its own it rarely causes
  it).
- Its evidence for a condition can be a wrong quote (bd8b445c: back pain
  "found" in a complaint that doesn't mention it). Idea: hide the AI's
  evidence for conditions the rules already found.
