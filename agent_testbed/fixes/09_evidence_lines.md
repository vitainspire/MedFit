# 09. Research lines and the "why" under each exercise

Manager's IDs: E2, E3, E4 · Size: small · Status: **built 2026-11-20** (option A)

## Problems and changes

### E2. The why and the dose disagree

- **P4, P5:** Walking's why says "a 10-minute walk after each main meal
  blunts the rise in sugar", next to a dose of 1 × 10 minutes.
- Cause: our own line in `data/exercise_benefits.csv`
  (`diabetes_controlled,walk`).
- Change: drop the after-meal part until the plan has days and times
  (fix 14): "walking-type exercise lowers HbA1c by about 0.5-0.7% when
  done most days of the week".

### E3. Reasons with no basis

- **P4:** Slow Breathing "helps you stay calm while you exercise": no
  evidence line, nothing in the record.
- **P5:** "balance training is advised for people with diabetes": our line
  says "for **older** people with diabetes"; the AI dropped "older". P5 is
  48.
- Cause: our code checks only the numbers in the AI's line, not its words.
- Change, options:
  - A. When the exercise has no evidence line for the patient's
    conditions, use the rules' standard line, not the AI's ("Breathing:
    the best-ranked option for this part of the plan").
  - B. Keep the AI's line, but drop it if it names a health effect
    (calm, stress, weight, sugar, BP…) with no evidence line.
  - For "older": don't offer the balance line under 60 (the line says
    "older people").
  - Recommended: A (simple and safe), plus the age limit on the balance line.

### E4. The walking figure is at the high end

- **P1:** "lowers resting BP by about 4-7 mmHg". Our source,
  `research/HYPERTENSION.md`: aerobic training −4.5 mmHg on average
  (Edwards 2023, 270 trials); 5–7 only in people who already have high BP
  (ACSM 2015).
- Change: "walking-type exercise lowers resting BP by about 4-5 mmHg
  (more when BP is high)". Same for marching rows.

## Done when

No why mentions after-meal walks; P4's and P5's breathing and balance
reasons no longer state unsupported effects; the BP line says 4-5.

## Built (2026-11-20, option A)

- `data/exercise_benefits.csv`: the 3 BP walking-type lines say "about 4-5
  mmHg (more when BP is already high), and one session keeps it lower for
  up to a day"; the 5 diabetes / prediabetes walking-type lines say
  "walking-type exercise on most days of the week lowers HbA1c by about
  0.5-0.7%" (no after-meal part).
- `agent/draft.py` → `_why()`: an exercise with **no research line** for
  the patient's conditions never gets the AI's line; it gets what its part
  of the plan trains, e.g. "Balance: trains steadiness on the feet. No
  research line for this patient's conditions; chosen by the safety
  rules." (`SLOT_WORKS`). With a research line, as before: the AI's line if
  its numbers check out, else our line.
- `store/plans.py` → `candidates()`: a research line about "older people"
  is offered only at 60+ (P5, 48, lost the balance line).
- Found while checking: each research line began with the condition's own
  name ("BP under control: …"), wrong now that fix 03 can call it "BP above
  target" or "control not known". Research lines now begin with the
  condition only: "BP:", "Diabetes:", "Asthma:" (`EVIDENCE_NAMES`).
- Tests in `tests/test_draft.py` (3 new, 3 updated); 446 pass.
- Checked (read-only, rules-draft reasons with the real codes, age, BMI):
  P1 "Standing on One Leg: Balance: trains steadiness on the feet. No
  research line…"; P4 "Slow Breathing: Breathing: slow, controlled
  breathing to end the session. No research line…" (was "helps you stay
  calm"); P5 has no "advised for people with diabetes" line. The AI's own
  lines show only after regenerating (end testing).
