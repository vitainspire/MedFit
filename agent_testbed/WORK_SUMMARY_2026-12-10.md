# Work summary, 10 December 2026

## In short

- **A weekly timetable for the patient.** The plan's week starts on the day
  the doctor approved it, and each exercise has its own days ("Your days:
  Wed · Fri · Sun"). The patient page lists today's exercises first.
- **An even week.** Strength exercises never fall on two days in a row, and
  the week is spread so every day has about the same number of exercises.
- **A suggested change when the patient reports a problem.** Rules first,
  then one AI call, shown to the doctor under the problem with "Apply in
  plan editor". A warning sign in the note shows the patient a fixed "stop
  and contact your doctor" message.
- **Docs brought up to date** (stale status lines and counts), and P1's plan
  and records cleared for a fresh test.
- **842 automatic tests pass** (815 on 9 Dec). Code committed on `nodoc`
  (`4a13ee0`).

## 1. The weekly timetable

Before: each exercise said "3 days a week", and the patient chose the days.
The "Today" card counted every exercise every day, so a patient who rightly
skipped a 3-day exercise never reached "all done".

| What | Now |
|---|---|
| The week | Day 1 = the approval day; Day 8 starts week 2. The same plan day is always the same weekday |
| Which days | Built by code from each exercise's days a week (`store/schedule.py`), never by the AI |
| Strength and holding (up to 3 days a week) | Never on two days in a row, Day 7 to the next Day 1 included; 4 days a week: Day 1, 3, 5, 7 |
| Everything else | Spread evenly, rest days apart |
| Evenness | Every combination is tried; the most even week wins; ties go to the earliest days (same plan → same timetable) |
| Stored? | No: worked out each time, so a doctor's edit rebuilds it from the same Day 1 |

P1's plan (walking 5 days, two strength 3 days, balance 3 days, breathing
every day) comes out at exactly 3 exercises every day. A plan with three
strength exercises gets them on different days instead of 4 exercises on
three days and 1 on the others (decided with the user: "everything should
be even").

**Progress, per plan-week** (replaces the rolling 7 days of 9 Dec):
- "This week: 2 of 3 days" per exercise. An exercise done on a day it wasn't
  planned counts ("extra"), up to its planned days.
- A missed day is missed: nothing moves to the next day. The last 7 days
  can still be marked, including last week's.
- Patient page: the strip is this plan-week (future days greyed), "Today's
  exercises", then "Not planned for this day" with "Mark as done (extra)",
  and "See your whole week".
- Doctor: the progress card shows this plan-week (✓ done, blue ✓ extra,
  – missed, ○ to come). The draft and the plan editor show "The patient's
  week", rebuilt as the doctor changes the days.

## 2. A suggested change for a reported problem

`agent/issue_advice.py`, made automatically in the background when the
patient sends a problem (the patient doesn't wait for the AI).

1. **Rules, at once:** a warning sign in the note (`warning_complaints.csv`)
   → the patient sees: "Stop exercising now and contact your doctor. If it
   is severe or doesn't get better with rest, go to the nearest hospital."
   No exercise is suggested; the doctor sees "stop and be seen first".
2. **Rules:** a body problem in the note ("pain in the knee") is added to the
   patient's conditions for this suggestion only, so the safety grid's
   rules for it apply. Matched by the alias file, plus a body word next to a
   pain word (POC, not clinically reviewed). Shoulder, ankle, foot → "a
   doctor decides", no AI call.
3. **AI:** one call picks easier dose, replace (only exercises the rules
   allow that aren't in the plan), pause or keep, with a short reason (our
   research lines are its only health facts) and a question to ask.
4. **Code checks it:** a wrong pick, a dose that doesn't exist, keeping an
   exercise no longer allowed, or a made-up number → the rules' own
   suggestion. An AI failure → the rules' suggestion.

**Doctor:** under each open problem, the suggestion with **Apply in plan
editor** (opens the editor with the change filled in; nothing changes for
the patient until Save), **Dismiss** and **Suggest again** (also for
problems reported before today).

**Needed for it:** assessments now save the BMI (`assessments.bmi`), so the
BMI 30+ rules apply. Older assessments have none until Generate plan runs
again.

## 3. Docs

- Status lines brought up to date: fixes 17, 19–22 (built, checked on
  screen), `KNOWN_ISSUES.md` (what's fixed; #2 no longer applies),
  `16_CARDS_STATUS.md` (last updated 30 Nov).
- Counts: 33 exercises in `README.md` and `QUESTIONS_FOR_DOCTOR.md`; Claude
  since 18 Nov in `PENDING_CHANGES.md`; a warning at the top of
  `RESEARCH_CONTEXT.md` that its lists are from October (38 conditions, 33
  exercises now). Its tables still need a full rewrite before it's used
  for research again.
- Today: `README.md` (patient tab, suggestions, new routes), `DATA_FLOW.md`
  (section 6a, new tables), `UI_PLAN_2026-12-09.md` (the plan-week change).

## 4. Temp DB

| What | Change |
|---|---|
| `assessments` | column `bmi` |
| `exercise_issues` | columns `warning`, `suggestion`, `suggestion_status` |
| P1 (6959e408) | deleted for a fresh test: 1 plan, 1 plan edit, 3 ticks, 1 problem, 43 drafts, 47 assessments. Kept: 24 crossed-out actions, 4 main-condition choices |

Found before the reset: P1's walking was taken out with "Edit plan" on
9 Dec, 18:26 (no name typed), most likely during that day's testing; not a
code problem.

## 5. Tests

- 842 pass. New: `tests/test_schedule.py` (strength never two days in a
  row, each exercise its number of days, an even week, 300 random plans),
  `tests/test_issue_advice.py` (warning signs, body words, refer problems,
  the AI's answer checked, fallbacks, saving). Changed: `test_progress.py`
  (plan-week), `test_patient_plan.py`.
- On the real backend (read-only): the progress, plan and plan-check
  answers for P1. **Not yet done:** the suggestion with the real AI, and the
  screens in a browser.

## 6. Next steps

1. On screen: Generate plan for P1, approve, check the timetable; report a
   problem with and without a warning sign; Apply a suggestion.
2. Decide: the condition buttons on the Current plan card too (today only on
   a draft).
3. Clinical review: the timetable rules and the body words in notes.
4. `RESEARCH_CONTEXT.md` tables, when research starts again.
