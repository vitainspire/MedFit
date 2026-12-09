# Work summary, 3 December 2026

## In short

- **Every plan now centres on the patient's main condition (fix 19).** The
  main condition comes from the record: what a doctor recorded, else the
  health history, else none (the doctor picks). The doctor can change it
  ("★ Main" / "Make main"). Every exercise's why starts with it.
- **Only research-backed whys (fix 21).** An AI "why" part is kept only
  where our research has a line for that condition and exercise; 11 obesity
  research lines added.
- **The balance place follows the patient (fix 20).** Balance stays at 60+,
  BMI under 18.5, or with no main condition; otherwise that place goes to an
  exercise our research links to the main condition (P1: Side Leg Raise for
  BP).
- **Research gaps filled for every common condition (fix 22).** 42 research
  lines (asthma, thyroid, depression, anxiety, cholesterol), 2 new research
  notes; asthma under 60 gets Pursed-lip Breathing in the balance place;
  balance kept for age says so ("Age 66: …").
- **All four test patients checked on screen: passed.**
- **757 automatic tests pass** (720 on 2 Dec). **Nothing committed today.**

## 1. Fix 19: the main condition

Started from P1 (`6959e408-f855-4f21-82b7-87a346012529`, 57 M): his real
problem is BP, but Standing on One Leg's why only mentioned weight.

- We checked the colleague's API first: its "patient type" counts visit
  diagnoses only (P2, P5 and 2da101ea came out "Skin" despite recorded
  asthma, diabetes, thyroid). Not used.
- **The rule (decided by the user):** doctor recorded → else health history
  → else no main condition (the doctor chooses). Several = all main. The
  doctor can change it; a crossed-out choice goes back to the record's.
- New: `store/main_condition.py`, table `main_conditions`,
  `POST /patients/{id}/main`, buttons in the condition list, the
  "Main condition: …" line in "Why this draft".
- Each why: the main condition first (the AI's checked part, else our
  research line, else "safe for it, but not aimed at it").
- Wording changed late in the day: with none, "No main condition: none of
  the active conditions was recorded by a doctor or in the health history"
  (the old "nothing recorded" was untrue when the doctor had crossed out BP).

## 2. Fix 21: only research-backed whys

882c28d0 (knee) showed made-up parts like "Knee: calm breathing between knee
exercises". Now a part is kept only where `exercise_benefits.csv` has a line
for that condition and exercise. 11 obesity lines added
(`research/OBESITY.md`: ACSM 2009, Vissers 2013, Sardeli 2018).

## 3. Fix 20: the balance place follows the patient

Every plan had the same five places (walking, leg strength, upper-body
strength, balance, breathing); balance had no reason for P1 (57, BP).

- Balance stays at 60+, BMI < 18.5, or with no main condition.
- Otherwise the place goes to an exercise with a research line for the main
  condition, not already offered. Nothing fits: balance stays.
- "Why this draft" says: "No balance exercise: under 60, and BP above target
  is the main condition; Side Leg Raise added for it instead."

## 4. Fix 22: research gaps for every condition

P2 (asthma, 57) still got balance and two strength exercises "not aimed at
asthma". Cause: our research (EAACI 2025) included strength for asthma, but
the lines were missing from `exercise_benefits.csv`. We then simulated a
plan for every main condition at ages 45 and 66:

| Main condition | Gap found | Now |
|---|---|---|
| Thyroid | balance kept at 45 | thyroid strength exercise in its place |
| Asthma | strength not linked; balance kept | strength linked (EAACI 2025); **Pursed-lip Breathing** in the balance place (part B) |
| Depression, anxiety | no lines at all (both doctor-recorded in the clinic data) | walking, strength, breathing lines (Noetel 2024, Singh 2023, Gordon 2017, Fincham 2023) |
| Cholesterol | no lines | walking line (Kodama 2007) |
| BP, diabetes, obesity, knee, hip, back, hand | none | unchanged |

- Part C: a balance exercise kept for age shows "Age 66: balance work is
  advised for older adults, to lower the risk of falls".
- New research notes: `research/DEPRESSION_ANXIETY.md`, `research/CHOLESTEROL.md`.
- Meeting talking points: end of `fixes/22_condition_research_gaps.md`.

## 5. On screen (tested by the user)

| Patient | What we checked | Result |
|---|---|---|
| P1 6959e408 (57, BP) | Every why starts with BP; Side Leg Raise; the "No balance" line | **Passed** |
| P1, BP crossed out | No main condition, balance back, BP reading rules still apply; new wording | **Passed** |
| P1, Obesity made main | "chosen by a doctor"; every why starts with Weight; Side Leg Raise | **Passed** |
| P2 069d26fe (57, asthma) | Pursed-lip + Belly Breathing; every why starts with Asthma | **Passed** |
| P3 30ca6dbf (66, asthma) | Balance kept with "Age 66: …"; asthma lines on strength | **Passed** |
| 882c28d0 (63, no main) | Balance with "Age 63: …" | **Passed** |

## 6. Decisions taken today

| Decision | |
|---|---|
| Main condition | Doctor recorded → health history → none (doctor picks); several = all main; doctor can change it |
| Balance age | 60 (one age across the app) |
| Nothing fits the main condition | Balance stays |
| Breathing place | Unchanged for now |
| Asthma | A second breathing exercise rather than a third strength one |
| Small items | Ignored for now (below) |

## 7. Found, not fixed (in fix 22 part D)

- **Two sets of readings on one day** (P1, 27 Oct: pulse 97 and 105): our
  rules keep one. No effect on P1 now (reading older than 30 days), but with
  a recent reading a dropped high pulse could skip the pulse rules. Fix later.
- The AI sometimes drops "with diet" from the obesity strength line.
- No main condition: the AI may leave out a condition's part (882c28d0's
  walking without the knee line); "Make main" fills it.
- Rare conditions without lines: PCOD, gout, disc problems, sprain, wrist.
- The breathing why for diabetes, BP, obesity: "not aimed at it" (honest; wording for the doctor).

## 8. All changes today

- Backend: `store/main_condition.py` (new), `store/models.py`,
  `store/seed.py`, `store/plans.py`, `agent/draft.py`, `agent/prompts.py`,
  `app/main.py`.
- Data: `data/exercise_benefits.csv` (+53 lines: 11 obesity, 42 fix 22).
- Frontend: `AgentPanel.jsx` (main buttons), `styles.css`.
- Tests: `test_main_condition.py`, `test_balance_slot.py` (new);
  `test_exercise_why.py`, `test_why_this_draft.py` updated.
- Docs: `fixes/19`, `20`, `21`, `22` (new), `fixes/README.md`,
  `DATA_FLOW.md`, `README.md`, `EXERCISE_WHY_NOTES.md`; research notes
  `OBESITY.md`, `DEPRESSION_ANXIETY.md`, `CHOLESTEROL.md` (new).

## 9. Next steps

1. Commit fixes 19–22 (when the user says).
2. Fix 18a: the "New conversation" button (planned, not built).
3. Fix 18 step 8 (clean-up, docs) and the P1–P5 chat question set.
4. The full P1–P5 retest of fix 17; open items 4–7 of `fixes/TEST_RUN_2026-11-30.md`.
5. Fix 22 part D, starting with readings on the same day.
