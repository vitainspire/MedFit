# 11. A fixed "Ask before approving" list on every draft

Manager's IDs: B6, A9 · Size: medium · Status: **built 2026-11-20**

## Problem

The "missing information" list is written by the AI, so it differs between
patients with the same condition, and standard questions are often left
out.

## Seen in

- **P4** lists complications, treatment and activity level; **P5** (same
  condition, diabetes) only height and diagnosis.
- **P3** (66): no question on exertion, falls or smoking.
- **P4** (33 F): pregnancy not asked.
- **P1:** leg pain and the pulse trend not asked (see fix 10).

## Change

1. New data file `data/ask_before_approving.csv`: `who, question`.
   - Everyone: chest pain, breathlessness or dizziness on exertion; leg
     pain on walking; current activity (how much walking a day); smoking.
   - Age 60+: falls in the last year.
   - Women 18–49: pregnant or planning a pregnancy.
   - Per condition: diabetes: feet and eyes checked, sugar tablets or
     insulin; asthma: how often the inhaler is used, symptoms at night;
     BP: home readings; skin: is the skin broken; thyroid: on treatment.
2. `agent/draft.py`: the draft carries the list (code, not the AI), plus
   the patient's own items from the rules (e.g. fix 10's leg pain, fix 08's
   height).
3. The AI's `missing` list stays, below it, for anything else.
4. Doctor screen (`AgentPanel.jsx`): an "Ask before approving" box on the
   review card. Ticking isn't required (the doctor decides).
5. Tests: two diabetes patients get the same questions; a 33-year-old woman
   gets the pregnancy question; a 66-year-old gets falls.

## Built (2026-11-20)

- `backend/data/ask_before_approving.csv` (`who, question, note`): 14
  questions for everyone, age 60+ (falls, and getting down to the floor
  and up: the ability question from R1/R2), women 18–49 (pregnancy), and
  diabetes, asthma, BP, skin, thyroid and back pain. Loaded at startup into
  the table `ask_before_approving` (`store/models.py` `AskQuestion`,
  `store/seed.py`).
- `agent/draft.py` → `ask_first()`: every draft (AI, rules or "doctor must
  write") stores its list in `plan_proposals.ask_first` (new column, added
  at startup like earlier ones), plus "From the record: …" for the rules'
  own items that ask the doctor to check something (leg pain, a changed
  height, dizziness).
- `frontend/src/AgentPanel.jsx`: an "Ask before approving" list on the
  review card, under the assessment. Nothing to tick.
- The AI's "missing" list stays.
- Tests in `tests/test_patient_advice.py` (6 new); 456 pass.
- Tested with Claude on the 5 patients: see `TEST_RUN_2026-11-20.md`.

## Done when

Every draft shows the list; P1's includes leg pain; P4's includes
pregnancy; P3's includes falls and smoking.
