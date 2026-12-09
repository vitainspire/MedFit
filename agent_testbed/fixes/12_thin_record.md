# 12. Mark a draft "provisional" when the record is thin or old

Manager's ID: B8 · Size: small · Status: **built 2026-11-20** (provisional draft, not "information needed")

## Problem

A full, confident plan is drafted even from one visit made weeks ago.

## Seen in

- **P3:** one visit (26 Sep, cough and cold), 55 days before the draft.
- **P4:** one visit (6 Oct, skin pigmentation), 45 days before.
- **P5:** one visit (9 Sep, itching), 72 days before.

## Change

1. Rule (POC values): a draft is **provisional** when the record has
   fewer than 2 visit dates, or the latest visit is more than 30 days old.
2. The draft is still made (the doctor decides), with a line at the top:
   "Provisional: based on 1 visit, 55 days ago. Please check the questions
   below before approving." (The questions: fix 11.)
3. When the only visit was for a short illness (cold, fever, cough), add a
   concern: "The only visit was for an acute illness; check it has
   settled."
4. Values in `data/time_windows.csv` (new row) so they can change without
   code.
5. Tests: 1 visit → provisional; 3 visits, latest 10 days ago → not.

## Done when

P3, P4 and P5 drafts are marked provisional with their questions.

## Built (2026-11-20)

- `data/time_windows.csv`: new row `latest_visit,record,30` (POC);
  `store/seed.py` accepts it; `Reference.latest_visit_days()`.
- `agent/draft.py` → `provisional_line()`: fewer than 2 visit dates, or the
  latest visit more than 30 days ago → "Provisional draft: based on 1 visit
  (2026-09-26), the latest 55 days ago. Please check the questions below
  before approving." It opens the draft's reason and is the first item of
  "Ask before approving". The draft is still made. `patient_profile()`
  carries the record's span (first, last, number of visit dates).
- `agent/routing.py` → `_short_illness_concerns()`: one visit, for a short
  illness (cold, cough, fever, throat, flu, viral, vomiting, loose motions)
  → concern "The only visit (…) was for a short illness: "…". Please check
  it has passed." (also in "Ask before approving").
- Tests (5 new, 1 updated); 463 pass.
- Tested with Claude on the 5 patients (in memory only): P3, P4, P5
  provisional as planned; **P1 (latest visit 41 days ago) and P2 (48 days)
  too**, by the 30-day rule: this test data is old. P3 also gets the
  short-illness concern.
- Seen in the same run, not caused by this fix: the AI rated P4 "severe"
  with no reason ("no exercise-limiting complaint recorded"), so her draft
  became "a doctor must write"; it was "moderate" in the 3 earlier runs.
  Known issue #6 (the AI can only raise severity). To decide: see 15.

## Decide

- The manager suggests "information needed" (no draft) for P3. We
  propose a provisional draft instead, since the doctor reviews every
  plan. **Agreed 2026-11-20: provisional draft.**
- Is 30 days the right limit? With this test data it marks all 5 patients.
