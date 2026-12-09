# Work summary, 16 November 2026

## In short

Today we tested the agent on the colleague's dashboard patients, comparing
our result with her summary of the same patient, and fixed what that showed:
- **3 of the 5 dashboard patients tested, all correct.** Two were rightly
  sent to a doctor (shoulder pain; tingling in the hand), one got an AI
  draft that follows every rule.
- **9 fixes**, mostly in what the doctor sees: the right current medicines,
  the colleague's clinical flags with their dates, how medicines affect
  exercise, and honest "under control" labels.
- **Built after the meeting: a balanced plan.** Every draft is now walking,
  leg strength, upper-body strength, balance and breathing, instead of
  whatever the AI picked. Retested on 6959e408.
- **One change to decide** (not built yet): one hidden flag. Details in
  `PENDING_CHANGES.md`.

As always, **nothing reaches a patient until a doctor approves the plan**.
No safety rule was made less strict today.

## 1. Testing: the colleague's 5 dashboard patients

We compared each result with her dashboard (`patient_dashboard.html`) and
her live API. Full notes per patient in `TESTING_CHECKLIST.md` ("Round 2
results").

| # | Patient | Result | Why | As expected? |
|---|---|---|---|---|
| 29 | bd8b445c, 50 M, diabetes + BP | Doctor | Shoulder pain: we have no shoulder exercises | Yes |
| 30 | 016e4c77, 40 F, diabetes + BP | Doctor | Tingling in the hand (10 Jul) | Yes |
| 33 | 6959e408, 57 M, BP, BMI 31.2 | **AI draft** | Latest BP 133/87 is below 140/90; no floor or high-impact exercises (BMI 30+). Retested with the balanced plan (section 3) | Yes |
| 31, 32 | | Not yet tested | | |

**Where we differ from her summary, by design:**
- BP: we say "under control" for exercise safety (latest reading not flagged
  high); she flags "above the 130/80 target", a treatment target. Both right.
- Missed follow-ups: her dashboard file shows more than we do; her live API
  now marks some of them "attended off date", and we follow the API.

## 2. What we fixed

| # | Problem | Fix |
|---|---|---|
| 1 | When the AI step failed, the screen didn't say so | A warning on the assessment. Today's cause: the AI service key had stopped working; replaced |
| 2 | "Current medicines" listed every medicine ever prescribed (28 for one patient; 7 on his latest prescription) | Read from the latest prescription, with doses; each past visit shows its own medicines |
| 3 | The AI wrote "controlled diabetes" when the rules couldn't know | Such words are removed from the AI's text; control is decided by the rules only |
| 4 | The doctor didn't see the colleague's clinical flags in the assessment | Shown as "Clinic flag: …" lines with their dates. Medicine flags are left out, and past flags older than 6 months |
| 5 | Medicines that change exercise (e.g. sugar tablets: low sugar during exercise) were not mentioned | The AI sees prescriptions from the last 90 days and writes one "Medicine: …" line per medicine that matters. It never suggests a medicine change, and no rule uses medicines |
| 6 | Evidence lines were repeated or used raw field names | Cleaned up. A first version also removed two real evidence lines; caught in testing and fixed the same day |
| 7 | Sugar results named "Glucose" or "BLOOD SUGAR RANDOM" in lab reports were not read | Added (only makes the rules stricter) |
| 8 | The AI's one-line summary named things only from the colleague's flags ("dyslipidaemia") | Told to write it from the diagnoses and complaints only. Partly works (see section 4) |
| 9 | "Sugar under control" was shown from a reading 102 days old | An old **normal** reading now shows "control not known"; an old **high** reading still sends the patient to a doctor |

Two new settings in `backend/data/time_windows.csv` (change a number and
restart): clinic flags count for 183 days, medicines for 90 days. Both are
POC values, to confirm with the doctor.

## 3. Built after the meeting: a balanced plan

**Problem:** the AI picked exercises from the whole allowed list as it
liked. 6959e408 (BP, overweight) got knee and neck exercises with no knee
or neck problem, while Sit to Stand and Wall Push-up, backed by the BP
research, were left out.

**Now:** every draft has the same shape, set by the rules:

| Part | 6959e408 got |
|---|---|
| Walking-type (always first) | Walking, 10 min |
| Leg strength | Sit to Stand, 2 × 5 (note: use a sturdy chair) |
| Upper-body strength | Wall Push-up, 2 × 5 |
| Balance | Standing on One Leg, 2 × 10 s each side |
| Breathing (cool-down, last) | Slow Breathing, 5 min |

- Each part gets the most useful exercise for the patient's conditions. The
  AI may choose among the best 3 of each part (e.g. a knee exercise for a
  knee patient) and writes the reasons; it can't add anything else, and the
  rules still set the doses.
- A mild caution (like "use a sturdy chair") no longer pushes a good
  exercise to the bottom of the list; the note goes to the doctor.
- Safety is unchanged: holding exercises (they raise BP) are never chosen,
  and at BP 160+ the strength parts are left out.
- A first retest fell back to the rules' plan because the AI wrote an
  exercise's name ("walking") instead of its id; names are now accepted.
  Retested: AI draft as in the table above.
- Side effect: plans look more alike across patients (we have only one
  upper-body exercise). More exercises later would add variety.

This is step 5 of the exercise plan (`EXERCISE_FIT_TRACKER.md`): "a
balanced mix". Still to do in step 5: how often and how long (days a week,
minutes).

## 3a. Still to decide (`PENDING_CHANGES.md`)

**One hidden flag.** "No BP medicine prescribed since 6 Aug" (6959e408) is
dropped with the other medicine flags, but it means the BP is untreated.
Recommended: always show this kind of flag. Display only; no rule changes.

## 4. Known AI limits (accepted for now)

The AI model (gpt-4o-mini) doesn't always follow its instructions: its
concerns repeat the colleague's flags, its summary sometimes adds things
("high cholesterol" from one lab result), and it wrote "low sugar risk" for
Metformin. None of this changes a decision: severity, conditions and the
allowed exercises all come from the rules. A stronger model could be tried
later.

## Checks

- **307 automatic tests pass** (259 on 13 Nov; 48 new today), including 600
  random drafts checked against every safety rule.
- The screen builds without errors.
- Checks on the colleague's API and our temporary database only **read**
  data. The colleague's API was down for a while during testing.
- **Not yet committed or pushed:** the live site (Render) doesn't have
  today's fixes yet.

## Questions for the doctors (added to `QUESTIONS_FOR_DOCTOR.md`)

1. **Medicines window:** 90 days from the prescription for every medicine,
   or longer for diabetes and BP medicines (usually taken for years)?
2. **Old high readings:** should an old high BP or sugar reading still send
   the patient to a doctor?
3. **BMI cut-off:** 30 (WHO) or 25 (Asian Indian)? One more example today.
4. **Blurred vision with diabetes:** stop an AI draft, or only a concern?

## Next

- Test the last two dashboard patients (#31, #32), and retest earlier
  AI-draft patients with the balanced plan.
- Decide the hidden-flag change.
- Commit and push so the live site gets today's work.
