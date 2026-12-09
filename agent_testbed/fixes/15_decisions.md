# 15. Decisions to discuss (our design, not bugs)

Manager's IDs: R1, R2, R3, R5, I3, B3, I5 · Status: **decided and built 2026-11-21**
(see "Decided" at the end)

These points are true, but the app does what we decided. Each needs a yes
or no before any change.

## R1, R2. Age 60+ and BMI 30+ limits

- Today: at 60+ doses one step lower, no running, no floor exercises; at
  BMI 30+ no running, no floor exercises. Provisional thresholds
  (`QUESTIONS_FOR_DOCTOR.md` 1a; leads' decision 2026-10-15).
- Seen: **P3** (66): a 5-minute walk, 2 × 3 repetitions. **P1, P4:** no
  floor exercises.
- Manager: decide by ability ("can he walk 10 minutes, get up from the
  floor unaided?").
- Our view: the record has no ability data. Option: add the two questions
  to fix 11's list, and keep the age/BMI rules as the default until the
  doctor answers. Change only if the leads agree.

## R3. One reading of 131/90 removes holding and vigorous exercises

- Today: BP at or above 140 systolic **or** 90 diastolic → no holding
  exercises (Wall Sit, Neck Hold), no vigorous (Running)
  (`data/reading_rules.csv`, from `research/HYPERTENSION.md`).
- Seen: **P4** 131/90 (diastolic 90) → removed; **P1** 133/87 → allowed
  with a caution. Working as designed; 90 diastolic is the standard
  threshold.
- Manager: use several readings; guidance restricts hard effort only at
  much higher BP.
- Our view: keep for safety (it removes only 3 exercises).
- **Partly done in fix 03 (2026-11-20):** the limits now use the average
  of the readings on the latest 3 dates. P4 has only one reading, so it
  still decides for her (cautious with one reading). The 140/90 threshold
  itself is unchanged.

## R5. Rules only make plans easier

- Today: the same starting dose for everyone under 60 (e.g. 2 × 5).
  Leads' decision: plans stay moderate; no automatic progression.
- Seen: **P4** (33) gets the same dose as the 57-year-olds.
- Option: a higher starting dose under 40 with no limiting condition.
  Needs the leads' OK.

## New (2026-11-20 test run): an unexplained "severe" from the AI

- The AI may raise severity, never lower it (`agent/routing.py`). In one
  of 4 runs it rated P4 "severe" while its own summary said "no
  exercise-limiting complaint recorded", with no concern or quote to back
  it; her draft became "a doctor must write". `KNOWN_ISSUES.md` #6.
- Options: A. keep (safe: the doctor writes the plan); B. an AI "severe"
  counts only with a reason (a concern or a quote of a warning sign),
  otherwise it becomes a concern "AI rated it severe without a reason";
  C. ask the AI for `severe_because` and require it.
- Our view: B or C. Both make one rule less strict, so they need a yes.

## I3. Language

- Instructions are in English; P2's and P5's doctors write notes in
  Marathi. Known issue #8 (most patients prefer Hindi): to raise with the
  CEO before patients use the page.

## B3. How we show the colleague's screening

- Her screening says "not suitable" for P2–P5 (classed by the visit's
  complaint, e.g. "Skin / Hair"). We don't change her screening.
- Our part: the note opens the draft's reason, and the AI often repeats it.
  Option: show it once, as a small line under the reason, and tell the AI
  not to repeat it.

## I5. Cues for younger patients

- Sit to Stand's caution "use a sturdy chair with armrests and push with
  the hands" (the BMI 30+ grid note) shows for a 33-year-old (P4).
- Option: show it only at 60+ or BMI 35+. Small grid/code change.
- (The balance point is wrong: Standing on One Leg's steps already say to
  hold a wall or chair.)

## Decided (2026-11-21)

Picked after the on-screen test run (`TEST_RUN_2026-11-21.md`). Items 1, 3
and 4 touch the leads' earlier decisions or make a rule less strict: to
confirm with the leads before or after building.

| # | Item | Decision |
|---|---|---|
| 1 | R1, R2 age 60+ / BMI 30+ | **Keep the rules as the safe default; add ability questions** to "Ask before approving". The doctor raises the dose or adds floor exercises from the answers |
| 2 | R3 BP 140/90 | **Keep 140/90**; when one reading alone sets the limits, ask for a repeat BP |
| 3 | R5 same dose under 60 | **Keep.** The doctor can raise it; the review after 28 days is where it steps up |
| 4 | AI "severe" with no reason | **Option C:** the AI must give `severe_because` with a quote from the record; empty or not found in the record → a concern for the doctor, not a stop. **Changed 2026-12-01 (middle way):** an AI "severe" stops the draft only when its quote is found in a visit's diagnosis; from a complaint (or no reason) it is a warning "AI suggests a doctor writes this plan: …" first on the draft. 6959e408 was moderate 3 times and severe once on the same record, on the complaint word "weakness" (20 Jul). Serious illnesses added as aliases the same day (DATA_FLOW.md section 4). **To tell the leads** (this item was still waiting for their yes) |
| 5 | I3 language | **No change now**; raise with the CEO before patients use the page |
| 6 | B3 screening note | **Show it once**, as a line at the end of "Why this draft"; the draft AI no longer reads it, so it can't repeat it |
| 7 | I5 armrest cue | **Reword the grid note for everyone** (no age or BMI logic) |

## Changes to build

**1. Ability questions** (data + a few lines of code)
- `data/ask_before_approving.csv`: new row `age60|bmi30, "Can they walk 10
  minutes without stopping?"`; the floor row's `who` becomes `age60|bmi30`.
- `agent/draft.py` → `ask_first()`: add the group `bmi30` when the
  patient's BMI is 30 or above (`plan_store.HIGH_BMI`).
- Tests: BMI 31 under 60 gets both questions; BMI 25 under 60 gets neither.

**2. Repeat BP** (code)
- `agent/draft.py` → `ask_first()`: when `assessment["readings"]["bp"]`
  has `count` 1 (one reading in 90 days), add "Repeat BP before
  approving: the limits come from one reading (131/90 on 2026-10-06)."
- Test: one reading → the item; average of 3 → no item.

**3. Same dose** — nothing to build.

**4. AI "severe" needs a reason** (code + prompt)
- `agent/assess.py` → `AIAssessment`: new optional field
  `severe_because: AIFinding | None` (quote + where), required by the
  prompt when severity is "severe".
- `agent/assess.py` → `_check()`: the quote must be found word for word in
  the record (the same check as for conditions); otherwise it is dropped.
- `agent/routing.py` → `finalize()`: an AI "severe" stops the AI draft only
  with a checked `severe_because` ("AI rated it severe: <problem>
  ("<quote>", <where>)"). Without one: the concern "The AI rated this case
  severe but gave no reason found in the record: <problem>. Please check."
  and the AI's severity counts as "moderate". Every rule-based severe
  reason is unchanged.
- `agent/prompts.py` (ASSESS, point 4): "If you choose severe, give
  severe_because: the exact words from PATIENT_RECORD that make it severe."
- Tests: severe with a real quote → still severe; severe with no quote or
  a made-up quote → moderate + the concern; rules severe stays severe
  whatever the AI says (existing 500-case test still passes).

**5. Language** — nothing to build (`KNOWN_ISSUES.md` #8 stays open).

**6. Screening note once** (code)
- `agent/draft.py` → `build_draft()` / `save()`: the note goes at the end
  of the reason, not the start.
- `agent/draft.py` → `patient_for_ai()`: leave `eligibility_note` out of
  what the draft AI reads.
- Test: the AI's input has no `eligibility_note`; the reason ends with it.

**7. Armrest cue** (data)
- `data/safety_grid.csv` line 308 (`obesity, sit_to_stand`): note becomes
  "Use a sturdy chair; armrests help if standing up is hard."

## Built (2026-11-21)

All of the above, as listed (items 3 and 5: nothing to build).
- `data/ask_before_approving.csv`, `data/safety_grid.csv` (items 1, 7).
- `agent/draft.py`: `ask_first()` (group `bmi30`), new `repeat_bp()` (it
  asks only when that one reading really limits the plan, e.g. 131/90; not
  for 113/76), the screening note last in the reason, and left out of
  `patient_for_ai()` (items 1, 2, 6).
- `agent/assess.py`: `SevereReason`, `AIAssessment.severe_because`, new
  `checked_severe()`; `finalize()` gets the checked answer, `ai_output`
  keeps the AI's own answer for audit. `agent/routing.py` → `finalize()`;
  `agent/prompts.py` (ASSESS, point 4) (item 4).
- Tests: `tests/test_decisions_15.py` (13 new); `tests/test_rules.py`: "AI
  severe makes it severe" replaced by 3 (with a reason, without one, rules
  severe stays severe). The 500-case "the AI never lowers what the rules
  decided" test still passes. 489 pass.
- **Checked on screen (2026-11-21, Claude Haiku, AI drafts):**
  - P1 (BMI 31.2, 57): both ability questions; no repeat BP (average of 3
    readings); new armrest note; moderate.
  - P4 (BMI 31.2, 33): both ability questions; "Repeat BP before
    approving: the limits come from one reading (131/90 on 2026-10-06)";
    new armrest note; the screening note once, at the end of "Why this
    draft", and the AI's reason no longer mentions it; moderate.
  - Still seen (open item 5 of `TEST_RUN_2026-11-21.md`): the AI's why line
    for Wall Push-up can leave out its research line (P4 this time; P1's
    whys carried the BP line in this run). Also minor AI wording: P1 Wall
    Push-up "without standing load on the legs" (it is done standing),
    Slow Breathing "a calm daily routine"; P4 Wall Push-up "a safe way".
