# 14. A weekly plan: days per week, effort, minutes per week, review date

Manager's IDs: B1, E1 · Size: large · Status: **built 2026-11-20**

## Problem

A plan holds sets × repetitions or minutes only. Nothing says how many
days a week, how hard, or when to review. The research benefits we quote
come from about 150 minutes a week, but the plan is a 10-minute walk.
Already a known gap (`EXERCISE_FIT_TRACKER.md` step 5, `POC_GAPS.md` §4).

## Seen in

- All five. **P1:** a 10-minute walk next to "lowers BP by 4-7 mmHg",
  which comes from about 150 minutes a week (E1).

## Change

1. `data/activity_taxonomy.csv`: per exercise, default **days per week**
   (from research: walking 5 days; strength 2–3 days, not on consecutive
   days; balance and breathing daily) and **effort** in plain words
   ("you can talk but not sing").
2. Plan: per exercise `days_per_week` and `effort`; per plan **minutes per
   week** (worked out) and a **review date** (POC: 4 weeks after approval).
3. Doctor screen: the fields are editable. Patient screen: "5 days a week ·
   10 minutes · you can talk but not sing", plus "Your doctor will review
   this plan on <date>".
4. Evidence lines (E1): store the dose each claim comes from (e.g.
   "about 150 min a week for 8+ weeks") and show it with the claim.
5. `violations()`: days per week within 1–7.

## Not taken

"A weekly step-up with a target" (B1): the leads decided **no automatic
progression** (plans stay moderate; a harder plan only on the patient's
request, doctor decides). The review date replaces it: at review the
doctor may raise the dose.

## Done when

Every exercise shows days per week and effort, the plan shows minutes per
week and a review date, and the patient text is built from them.

## Built (2026-11-20)

- `data/activity_taxonomy.csv`: two columns, `days_per_week` and `effort`
  (POC, from research/HYPERTENSION.md and DIABETES.md): walking-type 5
  days, running 3; strength and holding 3 (not on consecutive days);
  balance 3; breathing every day; mobility and stretches 5; hand exercises
  every day. Effort in plain words, e.g. walking "a pace where you can talk
  but not sing", strength "the last few repetitions feel somewhat hard;
  keep breathing". `store/models.py` (`Exercise`), `store/seed.py`.
- Every draft exercise (AI or rules) and every approved plan exercise
  carries `days_per_week` (`plan_entry`, `candidates`). The doctor can
  change it (1 to 7) in the review card; the API request model and
  `doctor_exercises()` accept it; `violations()` rejects a draft outside
  1–7; a change of days counts as a dose change.
- **Minutes per week** (walking-type: minutes × sets × days) on drafts and
  plans (`minutes_per_week()`); the review card shows it beside "research
  benefits at about 150".
- **Review date** = approval + 28 days (`data/time_windows.csv`, new row
  `review,plan,28`); no new database column.
- Patient page: "10 minutes · 5 days a week", "How hard: …", and "Your
  doctor will review this plan on <date>". Plans approved before this show
  each exercise's default days.
- **E1:** the BP and diabetes walking research lines now say "at about 150
  minutes a week"; a draft whose walking is below 150 adds: "Walking starts
  at 50 minutes a week; the research benefits are seen at about 150. The
  plan is reviewed 28 days after approval, when the dose can be raised."
- No automatic step-up (leads' decision): the review date replaces it.
- Tests (8 new, 4 updated); 474 pass. Frontend builds.
- Tested with Claude (in memory only), P1: draft Walking 1 × 10 min 5 days,
  Sit to Stand and Wall Push-up 2 × 5 3 days, Standing on One Leg 3 days,
  Slow Breathing every day; 50 minutes a week; approved in memory → patient
  page shows each "· N days a week" with "How hard", review on 2026-12-18.

## Decide

- Default days per week and the 4-week review: built as POC values from research; change in the CSVs if the doctor prefers others.
- Starting walk 10 min × 5 days = 50 min a week, building to 150 at the
  doctor's reviews. OK?
