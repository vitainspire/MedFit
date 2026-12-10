# 22. Research gaps: every main condition gets its own exercises (3 Dec 2026)

Status: **parts A, B and C built 3 Dec 2026**; 757 tests pass. Checked on
screen 8 Dec (P2: Pursed-lip Breathing in the balance place; P3: age reason), `TEST_RUN_2026-12-08.md`. Part D is for later. A: 42 lines added to
`backend/data/exercise_benefits.csv`. B: `store/plans.py`
`MAIN_SLOT_BREATHING_FIRST`. C: `agent/draft.py` `AGE_BALANCE`. Follows fixes 19 (main condition), 20 (balance place)
and 21 (only research-backed whys).

## The issue (found on screen, 3 Dec)

069d26fe (P2: 57, main condition asthma) got Standing on One Leg, and its
why said "Asthma: safe for it, but not aimed at it", as did Sit to Stand and
Wall Push-up. Three of five exercises had nothing to do with asthma.

Why it happened:

1. **Fix 20 needs a research line to give the balance place to the main
   condition.** Our asthma lines were only for walking and breathing, and the
   main-condition place took strength, mobility or stretch only. Nothing
   fitted, so balance came back.
2. **The research lines were incomplete, not the research.** `research/ASTHMA.md`
   already had the EAACI 2025 asthma exercise prescription: bodyweight
   strength 2–3 days a week, with Sit to Stand and Wall Push-up as examples.
   We never wrote those lines into `exercise_benefits.csv`.
3. **P3 (30ca6dbf, 66)** keeps balance because of his age (fix 20: 60+). The
   reason is right, but the why shows "Asthma: not aimed at it" instead of the
   age reason.

## Every condition checked (simulated plan, age 45 and 66, 3 Dec)

A plan for each condition that can be main, with that condition as main,
before and after part A. "✓" = the exercise has a research line for the main
condition.

| Main condition | How often in the clinic's condition lists | Before | After part A |
|---|---|---|---|
| BP | 372 | all ✓ except balance at 66 | same |
| Diabetes, prediabetes | 174 | all ✓ except breathing | same |
| Obesity | (BMI) | all ✓ except breathing, balance at 66 | same |
| **Underactive thyroid** | 30 | **balance kept at 45**: its 4 strength lines were all used by the leg slot | ✓ Side Leg Raise / Knee Straightening / Glute Bridge in the balance place |
| **Asthma** | 28 | **strength ✗, balance kept at 45** | strength ✓ (EAACI 2025); a 3rd strength exercise in the balance place (see part B) |
| **Depression** | 7 | **nothing ✓** (no research lines at all) | walking, strength and breathing ✓ (Noetel 2024, Fincham 2023) |
| **Anxiety** | 4 | **nothing ✓** | walking, strength and breathing ✓ (Singh 2023, Gordon 2017, Fincham 2023) |
| **High cholesterol** | (health history) | **nothing ✓** | walking ✓ (Kodama 2007); balance kept (no strength line yet) |
| Knee, hip, back, hand | visit diagnoses | ✓ | same |
| Tinea, dermatitis | visit diagnoses | walking ✓ only; balance kept | same (no exercise treats skin; correct) |
| PCOD, gout, bursitis, wrist, sprain, disc/stenosis/spondylosis | rare | nothing ✓ | **not done** (part D) |

Hyperthyroid, TB, anaemia, kidney disease, heart failure (also in the top 20)
are "refer": no plan, a doctor first. Not our gap.

## Part A: research lines added (done)

| Condition | Exercises | Source |
|---|---|---|
| Asthma | 7 strength exercises: "the asthma exercise guidance includes bodyweight strength 2-3 days a week; it asks little of the breathing" | EAACI 2025 (`research/ASTHMA.md`) |
| Underactive thyroid | Side Leg Raise, Seated Knee Straightening, Glute Bridge (same line as the other thyroid strength exercises) | Ahmad 2023 (`research/THYROID.md`) |
| Depression | walking-type 4, strength 7, breathing 3 | Noetel 2024, Fincham 2023 (`research/DEPRESSION_ANXIETY.md`, new) |
| Anxiety | walking-type 4, strength 7, breathing 3 | Singh 2023, Gordon 2017, Fincham 2023 (same file) |
| High cholesterol | walking-type 4 | Kodama 2007 (`research/CHOLESTEROL.md`, new) |

Honest limits written into the lines: asthma strength is "guidance includes
it" (no trial shows strength alone improves asthma); breathing for mood is
"small trials"; cholesterol is HDL only, "a little".

What it changes on our patients: **P2 (069d26fe)** now gets Seated Knee
Straightening or Mini Squat in place of Standing on One Leg, and Sit to Stand
and Wall Push-up get a real asthma why. P1 unchanged. P3 unchanged (66).

Test changed on purpose: `test_balance_slot.py` (asthma now fills the place;
"nothing fits → balance" now tested with tinea as main).

## Part B (built): for asthma, the place goes to a breathing exercise

For asthma the strongest condition-specific evidence is breathing exercises
(Cochrane, Santino 2020: better quality of life) and walking; strength is
general guidance. So for P2 a second breathing exercise, **Pursed-lip
Breathing** ("helps when breathless"), is a better use of the place than a
third strength exercise.

- `store/plans.py`: `MAIN_SLOT_BREATHING_FIRST = {"asthma_controlled"}`. For
  these main conditions the main-condition place may take a breathing
  exercise with a research line, ranked before strength, but never the
  breathing slot's own best option (so the plan keeps two different breathing
  exercises, e.g. Belly Breathing + Pursed-lip Breathing).
- Not for depression or anxiety: there strength has the stronger trials.
- P2 expected: Walking, Sit to Stand, Wall Push-up, **Pursed-lip Breathing**,
  Belly Breathing.

## Part C (built): the age reason for balance at 60+

When balance stays because of age (fix 20), its why gives that reason
instead of "<main>: safe for it, but not aimed at it":

> Age 66: balance work is advised for older adults, to lower the risk of falls

("to lower the risk of", not "prevent": our claim-word rule.) A main
condition with its own balance line (diabetes) keeps that line.

(WHO 2020: 65+, 3 days a week; ADA: 60+ in diabetes.) `agent/draft.py`
`why_parts()`: for a balance exercise at age ≥ `OLDER_AGE` with no main
condition line, the age part comes first. P3 expected: Standing on One Leg
with the age reason; P1 unchanged.

## Part D (later): the rest

- PCOD, gout, bursitis, wrist pain, sprain, and the back sub-types (slip disc,
  disc wear, stenosis, spondylosis): no research lines yet. Rare in the
  clinic's condition lists; they come from visit diagnoses, so they are seldom
  the main condition.
- Cholesterol strength line (weaker evidence; to look at).
- Breathing slot for diabetes, obesity, thyroid, knee, back: "safe for it,
  but not aimed at it" is honest (no evidence). Leave, or show it as the
  cool-down? For the doctor.
- Depression and anxiety safety-grid ranks are the default order (Dead Bug,
  Glute Bridge high). Not changed.
- Obesity: the AI dropped "with diet" from the strength line on P1 (seen
  3 Dec). Could require the words "with diet". Small, separate.

- **Two sets of readings on one day (seen 3 Dec, P1):** 27 Oct has 150/92 pulse 97 and 150/90 pulse 105; our rules keep one set per day (97). No effect on P1 now (his pulse is older than 30 days, so the pulse rules don't apply), but with a recent reading a dropped 105 or 125 could skip the pulse rules (100+: no vigorous; 120+: no plan). Fix later: use every set of readings from a day, the worst pulse for the rules.
- No main condition (882c28d0): the AI may leave out a condition's part although we have a research line (Walking without the knee line). Ignored for now: "Make main" fills it.

## For the meeting (short)

1. **What we saw:** an asthma patient under 60 got balance and two strength
   exercises with "not aimed at asthma". It looked like the plan ignored his
   main condition.
2. **Cause:** our research said the right things (EAACI 2025: strength is part
   of the asthma prescription), but the exercise-to-condition lines were
   missing, so the code couldn't use them. A data gap, not a rule error.
3. **We checked every condition the same way.** Thyroid had the same gap;
   depression, anxiety and cholesterol had no lines at all, though depression
   and anxiety are doctor-recorded in the clinic data and have strong
   research (exercise is a core treatment for depression, BMJ 2024).
4. **Done today:** 42 research lines from 7 sources. Every common main
   condition (BP, diabetes, thyroid, asthma, depression, anxiety) now has its
   own exercises in every place of the plan.
5. **To decide:** (B) asthma gets a second breathing exercise instead of a
   third strength one; (C) older patients see the age reason for balance;
   (D) the rare conditions and the breathing-slot wording.
6. **Limits we say out loud:** not clinically reviewed; some lines are
   guidance-level (asthma strength) or small trials (breathing for mood).

## Files

- Changed: `backend/data/exercise_benefits.csv` (+42), `backend/tests/test_balance_slot.py`.
- New: `research/DEPRESSION_ANXIETY.md`, `research/CHOLESTEROL.md`.
- Parts B, C: `store/plans.py`, `agent/draft.py`; tests in `test_balance_slot.py` (asthma slots, depression
  not breathing-first, asthma rules draft), `test_main_condition.py` (age reason), `test_exercise_why.py`
  (882c28d0, 63: age reason on Standing on One Leg).

## On screen (after a backend restart, Generate again)

| Patient | Expected |
|---|---|
| P2 069d26fe (57, asthma) | Walking, Sit to Stand, Wall Push-up, **Pursed-lip Breathing** (or Slow Breathing), Belly Breathing; every why starts with Asthma; "No balance exercise … Pursed-lip Breathing added for it instead" |
| P3 30ca6dbf (66, asthma) | Standing on One Leg kept, why: "Age 66: balance work is advised for older adults, to lower the risk of falls"; Sit to Stand and Wall Push-up with the asthma line |
| 882c28d0 (63, no main) | Standing on One Leg with the age reason |
| P1 6959e408 | Unchanged |
