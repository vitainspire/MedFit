# 04. A medicine course ends at prescription date + duration

Manager's ID: B7 (our part only) · Size: small · Status: **built 2026-11-20**

## Problem

The AI sees the latest prescription if it is within 90 days
(`data/time_windows.csv`, row `medicine`), whatever the course's length.
So a 5-day course from 8 weeks ago still produces a caution.

## Seen in

- **P3:** "may cause drowsiness" for a cough syrup and cetirizine,
  prescribed 26 Sep for 5–7 days. Ended early October; draft made 20 Nov.
- **P5:** steroid (prednisolone) and cetirizine cautions for 10-day
  courses from 9 Sep. Ended about 19 Sep; draft made 20 Nov.

## Change

1. The duration is in the medicine text, e.g. "Azee — 1-0-0 · After food ·
   5 days". `agent/assess.py` (`_latest_prescription`, `_visits_for_ai`):
   read "N days" (also weeks, months); the course is current if it ends
   on or after today. No duration given: keep the 90-day window.
2. Ended courses are left out of what the AI sees, so no caution is
   written for them.
3. Tests: a 5-day course 50 days ago → left out; a 30-day course 10 days
   ago → kept; no duration → 90-day window.

This only filters what the AI reads. No rule is built on medicine names
(our no-medicines decision stands).

## Not taken

Brand-to-generic lookup, "unrecognised medicine" flags, weekly-dose
checks: medicine rules, which we don't build. The "itranus" flag is the
colleague's.

## Done when

P3 and P5 show no medicine cautions.

## Built (2026-11-20)

- `agent/assess.py`: `course_days()` reads the length from the medicine's
  duration field, else from its text ("· 5 days", "2 weeks", "1 month");
  `_latest_prescription()` keeps only the medicines still being taken
  (prescription date + duration ≥ today). No duration written: the 90-day
  window, as before. Nothing left: the AI gets the prescription date, no
  medicines and the note "every course on this prescription has ended"
  (changed after the test run: with nothing sent, the AI listed "current
  medicines" as missing), so it writes no medicine notes.
- Only the latest prescription is filtered (the medicine notes come from
  it). The visits keep their medicines under the 90-day rule: the AI also
  uses them to find conditions (e.g. Amlodipine → BP).
- Tests in `tests/test_clinic_api.py`; 429 pass. Not yet checked on the
  real records (testing after all fixes).
